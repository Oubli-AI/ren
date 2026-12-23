// Run with Electron (not node): unset ELECTRON_RUN_AS_NODE; electron tests/runtime.cjs
const { app, BrowserWindow, WebContentsView } = require('electron');
const assert = require('node:assert/strict');
const { createServer } = require('node:http');
const { promisify } = require('node:util');
const { execFile } = require('node:child_process');
const { setActiveWebContentsSupplier, setTabController, startElectronPlaywrightMcp } = require('../dist/electron');

app.whenReady().then(async () => {
  const site = createServer((req, res) => {
    res.setHeader('content-type', 'text/html');
    if (req.url === '/next') return res.end('<title>Next page</title><main><h1>Verified destination</h1></main>');
    // An ad-style iframe, added after load, whose response never completes.
    if (req.url === '/hang') return res.write('<p>still loading');
    if (req.url === '/ads') return res.end(`<title>Ads page</title><main><h1>Usable page</h1><button>Search</button></main>
      <script>addEventListener('load', () => { const f = document.createElement('iframe'); f.src = '/hang'; document.body.append(f); });</script>`);
    res.end(`<title>Fixture</title><main><h1>Fixture page</h1>
      <button id="first">First</button><a id="target" href="/next">Destination</a>
      <a href="/next" target="_blank" id="popup">New tab</a>
      ${Array.from({ length: 150 }, (_, i) => `<button>Button ${i}</button>`).join('')}
      <p>${'Bounded text. '.repeat(20000)}</p></main>`);
  });
  await new Promise(resolve => site.listen(0, '127.0.0.1', resolve));
  const url = `http://127.0.0.1:${site.address().port}`;
  const windows = [];
  let active;
  const list = () => windows.filter(w => !w.isDestroyed()).map((w, index) => ({
    id: String(w.id), index, url: w.webContents.getURL(), title: w.getTitle(), active: w === active,
  }));
  const create = (href = 'about:blank') => {
    const w = new BrowserWindow({ width: 900, height: 700, show: true, webPreferences: { sandbox: true } });
    windows.push(w);
    active = w;
    w.webContents.setWindowOpenHandler(({ url }) => { create(url); return { action: 'deny' }; });
    w.loadURL(href);
    return list().find(t => t.active);
  };
  create(url);
  setActiveWebContentsSupplier(() => active.webContents);
  let splitState = { mode: 'single', panes: {} };
  const controller = { list, create,
    select: ({ id, index }) => { active = windows.find(w => String(w.id) === id) || windows[index]; active.show(); return list().find(t => t.active); },
    close: () => { active.close(); active = windows.find(w => !w.isDestroyed()); return { tabs: list() }; },
    navigate: ({ url }) => { active.loadURL(url); return list().find(t => t.active); },
    getSplit: () => splitState,
    split: ({ layout, position, id, index, tabIds }) => {
      const current = list();
      const chosen = tabIds && tabIds.length ? tabIds : current.slice(0, 2).map(t => t.id);
      splitState = { mode: layout === '2x2' ? 'split-4' : 'split-2', panes: { left: chosen[0], right: chosen[1] || String(id || index || '') }, position: position || null };
      return { split: splitState, tabs: list() };
    },
    unsplit: () => { splitState = { mode: 'single', panes: {} }; return { split: splitState, tabs: list() }; },
  };
  setTabController(controller);
  const runtime = await startElectronPlaywrightMcp({ electronPort: 19300, playwrightPort: 19301, requireApproval: false, screenshotTimeoutMs: 1500 });
  const call = async (path, body) => {
    const r = await fetch(`http://127.0.0.1:19301/mcp${path}`, body === undefined ? {} : {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
    });
    const value = await r.json();
    assert.equal(r.ok, true, JSON.stringify(value));
    return value;
  };
  try {
    // Ordinary HTTP pages may not expose crypto.randomUUID in the page context.
    await active.webContents.debugger.attach('1.3');
    await active.webContents.debugger.sendCommand('Page.addScriptToEvaluateOnNewDocument', {
      source: 'Object.defineProperty(crypto, "randomUUID", { value: undefined });',
    });
    const initial = await call('/navigate', { url });
    assert.equal(initial.snapshot.title, 'Fixture');
    assert.ok(JSON.stringify(initial).length < 40000);
    assert.equal(initial.snapshot.html, undefined);
    assert.equal(initial.snapshot.textTruncated, true);
    assert.equal(initial.snapshot.elements.length, 60);
    assert.equal(initial.snapshot.nextOffset, 60);
    const ref = initial.snapshot.elements.find(e => e.name === 'Destination').ref;
    const next = await call('/snapshot?offset=60&selector=main');
    assert.equal(next.snapshot.elements.length, 60);
    assert.equal(next.snapshot.nextOffset, 120);
    const js = await call('/run-script', { code: '() => { document.querySelector("#first").remove(); return { ok: true }; }' });
    assert.deepEqual(js.result, { ok: true });
    assert.equal(js.snapshot.elements.find(e => e.name === 'Destination').ref, ref);
    await call('/run-script', { code: '() => { window.detachedTarget = document.querySelector("#target"); window.detachedTarget.remove(); }' });
    const reinserted = await call('/run-script', { code: '() => document.querySelector("main").prepend(window.detachedTarget)' });
    assert.equal(reinserted.snapshot.elements.find(e => e.name === 'Destination').ref, ref);
    const shot = await call('/screenshot', { includeBase64: true });
    assert.ok(Buffer.from(shot.data, 'base64').subarray(0, 8).equals(Buffer.from('89504e470d0a1a0a', 'hex')));

    // Native Strands MCP decoding and Responses formatting, not just HTTP JSON.
    if (process.env.RON_TEST_PYTHON) {
      const { stdout } = await promisify(execFile)(process.env.RON_TEST_PYTHON, ['-c', `
from mcp import stdio_client, StdioServerParameters
from strands.tools.mcp import MCPClient
from strands.models.openai_responses import OpenAIResponsesModel
import os, sys
params = StdioServerParameters(command=sys.executable, args=['-m', 'electron_playwright_mcp.server'], env={**os.environ, 'ELECTRON_PLAYWRIGHT_MCP_PLAYWRIGHT_URL': 'http://127.0.0.1:19301/mcp'})
with MCPClient(lambda: stdio_client(params)) as client:
    result = client.call_tool_sync('shot', 'playwright_browser_take_screenshot', {})
    images = [b['image'] for b in result['content'] if 'image' in b]
    assert len(images) == 1 and images[0]['source']['bytes'].startswith(b'\\x89PNG')
    formatted = OpenAIResponsesModel._format_request_tool_message(result)
    assert any(b['type'] == 'input_image' for b in formatted['output'])
    print('Native MCP -> Strands -> Responses image delivery passed')
`], { timeout: 30000 });
      console.log(stdout.trim());
    }
    // A follow-up search on a page with no search still answers, the outline is whole, and requests are listed.
    assert.equal((await call('/find', { text: 'Button 14', findNext: false })).matches, 11);
    assert.equal((await call('/find', { text: 'Button 14', findNext: false })).activeMatchOrdinal, 2);
    assert.equal((await call('/find', { text: 'not on this page' })).matches, 0);
    const outline = (await call('/snapshot?mode=ax')).snapshot.nodes;
    assert.ok(outline.length > 150 && outline.some(n => n.name.length > 160), `outline is not cut: ${outline.length} items, longest ${Math.max(...outline.map(n => n.name.length))}`);
    const clicked = await call('/click', { ref });
    assert.ok((await call('/network/requests')).some(r => r.url === `${url}/next`), 'the page load itself is listed');
    assert.equal(clicked.snapshot.url, `${url}/next`);
    assert.equal(clicked.snapshot.tab.url, clicked.snapshot.url);
    assert.equal(clicked.snapshot.title, 'Next page');
    const stale = await fetch('http://127.0.0.1:19301/mcp/click', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ ref }) });
    assert.equal(stale.ok, false);
    assert.match((await stale.json()).error, /Stale or unknown ref/);
    const fresh = await call('/navigate', { url });
    const popup = fresh.snapshot.elements.find(e => e.name === 'New tab');
    const opened = await call('/click', { ref: popup.ref });
    assert.equal(opened.snapshot.url, `${url}/next`);
    assert.notEqual(opened.snapshot.tab.id, fresh.snapshot.tab.id);
    // S4: a subframe that never finishes loading must not fail navigation or snapshots of a loaded page.
    const adsStarted = Date.now();
    const ads = await call('/navigate', { url: `${url}/ads` });
    assert.equal(ads.snapshot.title, 'Ads page');
    assert.equal((await call('/snapshot')).snapshot.title, 'Ads page');
    assert.ok(Date.now() - adsStarted < 10000, 'a hanging iframe must not hold the main-frame wait');
    if (process.env.RON_TEST_CDC === '1') {
      const cdc = await call('/navigate', { url: 'https://www.cdc.gov/index.html' });
      assert.equal(new URL(cdc.snapshot.url).hostname, 'www.cdc.gov');
      assert.ok(JSON.stringify(cdc).length < 60000);
      const image = await call('/screenshot', {});
      console.log(`Live CDC: ${JSON.stringify(cdc).length} characters; screenshot ${image.path}; visible URL ${cdc.snapshot.tab.url}`);
    }
    // S2: the host reports the active tab has no visible surface (detached WebContentsView / internal page).
    setTabController({ ...controller, list: () => list().map(t => ({ ...t, visible: false })) });
    const hidden = await fetch('http://127.0.0.1:19301/mcp/screenshot', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' });
    assert.equal(hidden.ok, false, 'screenshot on an invisible tab must be refused');
    assert.match((await hidden.json()).error, /no visible page surface/);
    setTabController(controller);
    assert.equal((await fetch('http://127.0.0.1:19301/mcp/tabs')).ok, true, 'queue must not be wedged after refusal');
    // S3: a WebContentsView never attached to a window has no compositor surface; a full page's Page.captureScreenshot
    // never settles or refuses. The host did not report `visible`, so only the bounded capture can fail this request.
    const detached = new WebContentsView({ webPreferences: { sandbox: true } });
    await detached.webContents.loadURL('about:blank');
    setActiveWebContentsSupplier(() => detached.webContents);
    const empty = await fetch('http://127.0.0.1:19301/mcp/screenshot', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' });
    assert.match((await empty.json()).error, /no visible page surface/);
    const started = Date.now();
    const hung = await fetch('http://127.0.0.1:19301/mcp/screenshot', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{"fullPage":true}' });
    assert.equal(hung.ok, false, 'screenshot on a surfaceless view must fail, not hang');
    assert.match((await hung.json()).error, /timed out|Cannot take screenshot/);
    assert.ok(Date.now() - started < 5000, 'capture must be bounded');
    setActiveWebContentsSupplier(() => active.webContents);
    assert.equal((await fetch('http://127.0.0.1:19301/mcp/tabs')).ok, true, 'queue must not be wedged after a timed-out capture');
    detached.webContents.close();
    // S5: split/unsplit host tab controller contract + rejection of horizontal row layouts
    const badRowLayout = await fetch('http://127.0.0.1:19301/mcp/tabs', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ action: 'split', layout: '1x2' }),
    });
    assert.equal(badRowLayout.status, 400);
    assert.match((await badRowLayout.json()).error, /Horizontal row stacking is not supported/);

    const badRowPos = await fetch('http://127.0.0.1:19301/mcp/tabs', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ action: 'split', position: 'top' }),
    });
    assert.equal(badRowPos.status, 400);

    const splitRes = await call('/tabs', { action: 'split', layout: '50-50' });
    assert.equal(splitRes.status, 'split');
    assert.equal(splitRes.split.mode, 'split-2');
    const listedSplit = await (await fetch('http://127.0.0.1:19301/mcp/tabs')).json();
    assert.equal(listedSplit.split.mode, 'split-2');
    const unsplitRes = await call('/tabs', { action: 'unsplit', all: true });
    assert.equal(unsplitRes.status, 'unsplit');
    assert.equal(unsplitRes.split.mode, 'single');

    setActiveWebContentsSupplier(() => { throw new Error('No active test tab'); });
    const failed = await fetch('http://127.0.0.1:19301/mcp/snapshot');
    assert.equal(failed.ok, false); // must not fall back to a window/shell
    console.log('Runtime: bounded/paged snapshots, stable/stale refs, click navigation, popup targeting, screenshots and fail-closed supplier passed');
  } finally {
    await runtime.close();
    site.close();
    app.quit();
  }
}).catch(error => { console.error(error); app.exit(1); });