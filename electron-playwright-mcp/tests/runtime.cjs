// Run with Electron (not node): unset ELECTRON_RUN_AS_NODE; electron tests/runtime.cjs
const { app, BaseWindow, BrowserWindow, WebContentsView } = require('electron');
const assert = require('node:assert/strict');
const { createServer } = require('node:http');
const { promisify } = require('node:util');
const { execFile } = require('node:child_process');
const { configureElectronPlaywrightMcp, setActiveWebContentsSupplier, setTabController, startElectronPlaywrightMcp } = require('../dist/electron');

const config = configureElectronPlaywrightMcp({ electronPort: 19300, playwrightPort: 19301, remoteDebuggingPort: 19222, requireApproval: false });

// A form like Google Flights: a controlled combobox opens a dialog whose field has the same name as a field under it,
// and suggestions arrive a moment after typing.
const FLIGHTS = `<title>Flights</title><h1>Flights</h1><form>
  <input id="from" role="combobox" aria-label="Where from?" value="Los Angeles">
  <input id="under" aria-label="Where else?" value=""></form>
<script>
const from = document.getElementById('from');
from.addEventListener('click', () => {
  if (document.getElementById('dlg')) return;
  const d = document.createElement('div'); d.id = 'dlg'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Choose origin');
  d.innerHTML = '<input id="other" role="combobox" aria-label="Where else?"><ul role="listbox" id="lb"></ul>';
  document.body.appendChild(d);
  const other = document.getElementById('other'), lb = document.getElementById('lb');
  let state = from.value; other.value = state; other.focus();
  other.addEventListener('input', () => {
    state = other.value; other.value = state; lb.innerHTML = '';
    setTimeout(() => { if (state.startsWith('Palm')) for (const n of ['Palm Springs (PSP)', 'Palm Beach (PBI)']) {
      const li = document.createElement('li'); li.setAttribute('role', 'option'); li.textContent = n;
      li.addEventListener('click', () => { from.value = n; d.remove(); }); lb.appendChild(li); } }, 300);
  });
});
</script>`;

app.whenReady().then(async () => {
  const site = createServer((req, res) => {
    res.setHeader('content-type', 'text/html');
    if (req.url === '/next') return res.end('<title>Next page</title><main><h1>Verified destination</h1></main>');
    if (req.url === '/flights') return res.end(FLIGHTS);
    if (req.url === '/hang') return res.write('<p>still loading');
    if (req.url === '/many') return res.end(`<title>Many</title><main>${Array.from({ length: 70 }, (_, i) =>
      `<button onclick="document.title = 'Clicked ${i}'">Item ${i}</button>`).join('')}</main>`);
    if (req.url === '/ads') return res.end(`<title>Ads page</title><main><h1>Usable page</h1><button>Search</button></main>
      <script>addEventListener('load', () => { const f = document.createElement('iframe'); f.src = '/hang'; document.body.append(f); });</script>`);
    res.end(`<title>Fixture</title><main><h1>Fixture page</h1>
      <button id="first">First</button><a id="target" href="/next">Destination</a>
      ${Array.from({ length: 20 }, (_, i) => `<button>Button ${i}</button>`).join('')}</main>`);
  });
  await new Promise(resolve => site.listen(0, '127.0.0.1', resolve));
  const url = `http://127.0.0.1:${site.address().port}`;

  // The person's window, and Oubli's own tabs in a hidden window, as Oubli keeps them.
  const user = new BrowserWindow({ width: 900, height: 700, show: true });
  await user.loadURL(`data:text/html,<title>Mine</title><input id=mine autofocus value=typing>`);
  const host = new BaseWindow({ show: false, focusable: false, skipTaskbar: true, fullscreenable: false, width: 1200, height: 800 });
  const tabs = [];
  let target;
  const list = () => [{ id: 'user', index: 0, url: user.webContents.getURL(), title: 'Mine', owner: 'user', active: target === undefined },
    ...tabs.map((t, i) => ({ id: t.id, index: i + 1, url: t.view.webContents.getURL(), title: t.view.webContents.getTitle(), owner: 'agent', active: t === target, visible: true }))];
  const create = (href = 'about:blank') => {
    const view = new WebContentsView({ webPreferences: { sandbox: true, disableDialogs: true } });
    host.contentView.addChildView(view);
    view.setBounds({ x: 0, y: 0, width: 1200, height: 800 });
    view.webContents.setBackgroundThrottling(false);
    // Oubli's hidden tabs behave as the focused page (electron/main.ts hostAgentView).
    view.webContents.debugger.attach('1.3');
    void view.webContents.debugger.sendCommand('Emulation.setFocusEmulationEnabled', { enabled: true });
    view.webContents.setWindowOpenHandler(({ url }) => { create(url); return { action: 'deny' }; });
    target = { id: `agent-${tabs.length}`, view };
    tabs.push(target);
    void view.webContents.loadURL(href);
    return list().find(t => t.active);
  };
  setActiveWebContentsSupplier(() => (target ? target.view.webContents : user.webContents));
  setTabController({
    list, create,
    select: ({ id, index }) => { target = tabs.find(t => t.id === id) ?? tabs[index - 1]; return list().find(t => t.active); },
    close: () => { target.view.webContents.close(); tabs.splice(tabs.indexOf(target), 1); target = tabs.at(-1); return { tabs: list() }; },
    navigate: ({ url, direction }) => {
      if (url && !target) return create(url);
      const wc = target.view.webContents;
      if (url) void wc.loadURL(url);
      else if (direction === 'back') wc.navigationHistory.goBack();
      else if (direction === 'reload') wc.reload();
      return list().find(t => t.active);
    },
  });
  const runtime = await startElectronPlaywrightMcp(config);
  const base = 'http://127.0.0.1:19301/mcp';
  const request = (path, body, method = body === undefined ? 'GET' : 'POST') => fetch(`${base}${path}`, body === undefined ? { method } : {
    method, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
  });
  const call = async (path, body, method) => {
    const r = await request(path, body, method);
    const value = await r.json();
    assert.equal(r.ok, true, JSON.stringify(value));
    return value;
  };
  const ref = (snapshot, pattern) => {
    const line = snapshot.split('\n').find(l => pattern.test(l));
    assert.ok(line, `no line matching ${pattern} in\n${snapshot}`);
    return /\[ref=([^\]]+)\]/.exec(line)[1];
  };
  try {
    // The person's tab is the target: Oubli opens its own tab and the person's stays put.
    const initial = await call('/navigate', { url });
    assert.equal(initial.title, 'Fixture');
    assert.equal(initial.tab.owner, 'agent');
    assert.match(initial.snapshot, /link "Destination" \[ref=\w+\]/);
    assert.equal(user.webContents.getURL().startsWith('data:'), true);
    assert.equal(host.isVisible(), false);

    // Google Flights' case: fill replaces a controlled field's text, two same-named fields are told apart, suggestions have refs.
    await call('/navigate', { url: `${url}/flights` });
    const opened = await call('/click', { ref: ref((await call('/snapshot')).snapshot, /combobox "Where from\?"/) });
    const dialog = opened.snapshot.slice(opened.snapshot.indexOf('dialog "Choose origin"'));
    assert.match(opened.snapshot, /textbox "Where else\?"/);
    await call('/fill', { ref: ref(dialog, /combobox "Where else\?"/), value: 'Palm Springs' });
    assert.equal(await target.view.webContents.executeJavaScript('document.getElementById("other").value'), 'Palm Springs');
    await new Promise(resolve => setTimeout(resolve, 600));
    const suggestions = (await call('/snapshot')).snapshot;
    await call('/click', { ref: ref(suggestions, /option "Palm Springs \(PSP\)"/) });
    assert.equal(await target.view.webContents.executeJavaScript('document.getElementById("from").value'), 'Palm Springs (PSP)');
    const typed = await call('/type', { ref: ref((await call('/snapshot')).snapshot, /textbox "Where else\?"/), text: 'PSP', slowly: true });
    assert.match(typed.snapshot, /textbox "Where else\?".*: PSP$/m);

    // The person's own tab keeps its focus and its pop-up questions while Playwright is attached.
    assert.equal(await user.webContents.executeJavaScript('document.activeElement.id'), 'mine');
    let answered = false;
    user.webContents.executeJavaScript('confirm("Leave?")').then(() => { answered = true; });
    await new Promise(resolve => setTimeout(resolve, 1000));
    assert.equal(answered, false, 'Playwright must not dismiss a question on the person\'s tab');

    // Navigation, a link, history, a popup, scripts, requests, console, keys, scroll, screenshots.
    const fixture = await call('/navigate', { url });
    const js = await call('/run-script', { code: '() => { console.log("hello"); document.querySelector("#first").remove(); return { ok: true }; }' });
    assert.deepEqual(js.result, { ok: true });
    assert.ok((await call('/console')).some(m => m.text === 'hello'));
    await call('/keypress', { keys: ['Tab', 'ControlOrMeta+A'] });
    await call('/scroll', { deltaY: 200 });
    const clicked = await call('/click', { ref: ref(fixture.snapshot, /link "Destination"/) });
    assert.equal(clicked.title, 'Next page');
    assert.ok((await call('/network/requests')).some(r => r.url === `${url}/next` && r.status === 200));
    assert.equal((await call('/navigate', { direction: 'back' })).title, 'Fixture');
    const shot = await call('/screenshot', { includeBase64: true });
    assert.ok(Buffer.from(shot.data, 'base64').subarray(0, 8).equals(Buffer.from('89504e470d0a1a0a', 'hex')));
    const isWebp = (data) => { const bytes = Buffer.from(data, 'base64'); return bytes.subarray(0, 4).toString() === 'RIFF' && bytes.subarray(8, 12).toString() === 'WEBP'; };
    // WebP is Playwright's: a page kept off screen draws no frame for it, so Oubli's tab is shown first, as Watch Oubli does.
    const hiddenStarted = Date.now();
    assert.equal((await request('/screenshot', { format: 'webp' })).ok, false);
    console.log(`WebP on a hidden tab refused after ${Date.now() - hiddenStarted} ms`);
    host.showInactive();
    const webp = await call('/screenshot', { format: 'webp', includeBase64: true });
    assert.equal(webp.mimeType, 'image/webp');
    assert.ok(isWebp(webp.data));
    const back = await call('/snapshot');
    assert.ok(isWebp((await call('/screenshot', { format: 'webp', ref: ref(back.snapshot, /link "Destination"/), includeBase64: true })).data));
    assert.ok(isWebp((await call('/screenshot', { format: 'webp', fullPage: true, includeBase64: true })).data));
    host.hide();

    // The raw accessibility tree and DOM through Playwright's CDP session, and the controls 60 at a time.
    const ax = await call('/snapshot?mode=ax');
    assert.ok(ax.snapshot.nodes.some(n => n.role?.value === 'link' && n.name?.value === 'Destination'));
    const dom = await call('/snapshot?mode=dom');
    assert.ok(dom.snapshot.documents.length >= 1 && dom.snapshot.strings.includes('Destination'));
    await call('/navigate', { url: `${url}/many` });
    const first = await call('/snapshot?offset=0');
    assert.equal(first.elements.length, 60);
    assert.equal(first.nextOffset, 60);
    const rest = await call('/snapshot?offset=60');
    assert.equal(rest.elements.length, 10);
    assert.equal(rest.nextOffset, null);
    assert.match(rest.elements[5], /button "Item 65" \[ref=\w+\]/);
    assert.equal((await call('/click', { ref: ref(rest.elements[5], /button "Item 65"/) })).title, 'Clicked 65');

    // Native Strands MCP decoding and Responses formatting, not just HTTP JSON.
    if (process.env.RON_TEST_PYTHON) {
      const { stdout } = await promisify(execFile)(process.env.RON_TEST_PYTHON, ['-c', `
from mcp import stdio_client, StdioServerParameters
from strands.tools.mcp import MCPClient
import os, sys
params = StdioServerParameters(command=sys.executable, args=['-m', 'electron_playwright_mcp.server'], env={**os.environ, 'ELECTRON_PLAYWRIGHT_MCP_PLAYWRIGHT_URL': 'http://127.0.0.1:19301/mcp', 'ELECTRON_PLAYWRIGHT_MCP_REQUIRE_APPROVAL': 'false'})
with MCPClient(lambda: stdio_client(params)) as client:
    result = client.call_tool_sync('shot', 'playwright_browser_take_screenshot', {})
    images = [b['image'] for b in result['content'] if 'image' in b]
    assert len(images) == 1 and images[0]['source']['bytes'].startswith(b'\\x89PNG')
    snap = client.call_tool_sync('snap', 'playwright_browser_snapshot', {})
    assert 'ref=e' in str(snap['content'])
    print('Native MCP -> Strands: screenshot image and snapshot passed')
`], { timeout: 60000 });
      console.log(stdout.trim());
    }

    // A subframe that never finishes loading must not hold navigation of a loaded page.
    const adsStarted = Date.now();
    assert.equal((await call('/navigate', { url: `${url}/ads` })).title, 'Ads page');
    assert.ok(Date.now() - adsStarted < 10000, 'a hanging iframe must not hold the main-frame wait');

    // Find, a mock, the tab bar's split checks.
    assert.equal((await call('/navigate', { url })).title, 'Fixture');
    assert.equal((await call('/find', { text: 'Button 1', findNext: true })).matches, 11);
    await call('/network/mock', { pattern: '**/next', status: 200, body: '<title>Mocked</title>' });
    assert.equal((await call('/navigate', { url: `${url}/next` })).title, 'Mocked');
    await call('/network/mock', {}, 'DELETE');
    assert.equal((await call('/navigate', { url: `${url}/next` })).title, 'Next page');
    // Sign-ins: saved and restored through Electron's cookies and Playwright's local and session storage, for every open
    // site, the person's own tabs included, the person's others kept.
    const wc = target.view.webContents;
    const theirs = new BrowserWindow({ show: true });
    const theirSite = url.replace('127.0.0.1', 'localhost');
    await theirs.loadURL(`${theirSite}/next`);
    await theirs.webContents.executeJavaScript('localStorage.setItem("account", "theirs")');
    await wc.executeJavaScript('localStorage.setItem("signin", "yes"); sessionStorage.setItem("step", "2"); document.cookie = "sid=abc; path=/"');
    const stateFile = require('node:path').join(require('node:os').tmpdir(), `ren-state-${Date.now()}.json`);
    assert.deepEqual((await call('/storage/save', { path: stateFile })).origins.sort(), [url, theirSite].sort());
    await wc.executeJavaScript('localStorage.clear(); sessionStorage.clear()');
    await theirs.webContents.executeJavaScript('localStorage.clear()');
    await wc.session.cookies.remove(url, 'sid');
    await wc.session.cookies.set({ url, name: 'later', value: 'keep' });
    await call('/storage/restore', { path: stateFile });
    assert.equal(await wc.executeJavaScript('localStorage.getItem("signin")'), 'yes');
    assert.equal(await wc.executeJavaScript('sessionStorage.getItem("step")'), '2');
    assert.equal(await theirs.webContents.executeJavaScript('localStorage.getItem("account")'), 'theirs');
    assert.equal((await wc.session.cookies.get({ name: 'sid' }))[0]?.value, 'abc');
    assert.equal((await wc.session.cookies.get({ name: 'later' }))[0]?.value, 'keep');

    // Tabs opened and closed back to back: each new tab is found, a closed one is passed over.
    for (let i = 0; i < 10; i++) {
      await call('/tabs', { action: 'new', url });
      assert.equal((await call('/snapshot')).title, 'Fixture');
      await call('/tabs', { action: 'close' });
    }

    const badRowLayout = await request('/tabs', { action: 'split', layout: '1x2' });
    assert.equal(badRowLayout.status, 400);

    setActiveWebContentsSupplier(() => { throw new Error('No active test tab'); });
    assert.equal((await request('/snapshot')).ok, false); // must not fall back to a window/shell
    console.log('Runtime: Playwright fill/type/click/snapshot on hidden agent tabs, the person\'s tab untouched, navigation, screenshots (WebP too), raw tree, DOM, 60 at a time, requests, console, mocks, sign-ins on every open site passed');
  } finally {
    await runtime.close();
    site.close();
    app.quit();
  }
}).catch((error) => {
  console.error(error);
  app.exit(1);
});
