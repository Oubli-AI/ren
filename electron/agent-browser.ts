import type { WebContentsView } from 'electron'

/**
 * Oubli's browser tools as the ElevenLabs agents define them (client tools named `browser_*`, the same ones Oubli mobile
 * answers in `mcp/BrowserTools.kt`), answered on this window's own tabs. A page is read as the phone reads one: its
 * title, address, text and interactive elements, each with a `ref` that `browser_click` and `browser_type` take. Refs
 * belong to the page as it was last read. Every answer is JSON text, the way a client tool answers; a failure throws,
 * and the SDK hands its message to the agent.
 */

/** What the tools need of the window's tabs (`TabsManager`). */
export interface AgentBrowserTabs {
  /** Every tab; `isActive` is the one the agent works on, `owner` says whose it is ('user' is the person's). */
  list(): { id: string; url: string; title: string; owner: 'user' | 'agent'; isActive: boolean }[]
  /** Opens one of Oubli's own tabs on `url` in the background, makes it the agent's and returns its id. */
  open(url: string): string
  /** Makes a tab the agent's, without changing what the person sees. */
  select(id: string): boolean
  close(id: string): boolean
  /** Takes the agent's tab `id` to `url` and returns the tab that went there: one of the person's tabs stays put and Oubli opens its own. */
  navigate(id: string, url: string): string
  back(): boolean
  forward(): boolean
  reload(): boolean
  /** The tab's web page; none for one of Oubli's own pages (`ron://`), which the window draws itself. */
  view(id: string): WebContentsView | undefined
  displayed(id: string): boolean
}

/**
 * What the tools run in the page (Oubli mobile's `PAGE_SCRIPT`, without the vault, which is on the phone): `ren.read`
 * lists the visible interactive elements and keeps them as the page's refs; `ren.point` says where a ref is on screen,
 * as fractions of the viewport; `ren.click`, `ren.type` and `ren.scroll` act on a ref and say whether they could.
 */
const PAGE_SCRIPT = `
window.ren = window.ren || {
  refs: [],
  seen(e) { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; },
  label(e) { return (e.innerText || (e.type === 'password' ? '' : e.value) || e.placeholder || e.getAttribute('aria-label') || e.title || '').trim().replace(/\\s+/g, ' '); },
  read() {
    this.refs = [...document.querySelectorAll('a[href],button,input:not([type=hidden]),textarea,select,[role=button],[role=link],[contenteditable=true]')].filter(this.seen);
    return JSON.stringify({
      url: location.href, title: document.title, text: document.body ? document.body.innerText : '',
      elements: this.refs.map((e, i) => ({ ref: i + 1, tag: e.tagName.toLowerCase(), type: e.getAttribute('type'), label: this.label(e), href: e.href || null })),
    });
  },
  target(ref) { const e = this.refs[ref - 1]; return e && e.isConnected && this.seen(e) ? e : null; },
  missing(ref) { return JSON.stringify({ ok: false, error: 'No element ' + ref + ' on the page as it is now. Read the page again.' }); },
  point(ref) {
    const e = this.target(ref);
    if (!e) return this.missing(ref);
    e.scrollIntoView({ block: 'center' });
    const r = e.getClientRects()[0], v = window.visualViewport;
    return JSON.stringify({ ok: true, x: (r.left + r.width / 2 - v.offsetLeft) / v.width, y: (r.top + r.height / 2 - v.offsetTop) / v.height });
  },
  click(ref) {
    const e = this.target(ref);
    if (!e) return this.missing(ref);
    e.scrollIntoView({ block: 'center' }); e.click();
    return JSON.stringify({ ok: true });
  },
  type(ref, text, submit) {
    const e = this.target(ref);
    if (!e) return this.missing(ref);
    e.scrollIntoView({ block: 'center' }); e.focus();
    if (e.isContentEditable) e.textContent = text;
    else {
      const proto = e.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : e.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(e, text);
    }
    e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true }));
    if (submit) { if (e.form) e.form.requestSubmit(); else e.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true })); }
    return JSON.stringify({ ok: true });
  },
  scroll(direction) { window.scrollBy({ top: direction * window.innerHeight, behavior: 'instant' }); return JSON.stringify({ ok: true }); },
};`

function record(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : {}
}

function text(input: Record<string, unknown>, key: string): string {
  const value = input[key]
  if (typeof value !== 'string' || !value.trim()) throw new Error(`${key} is required.`)
  return value
}

/** A page as `ren.read` answers it, as markdown: title, address, text, then one line per element ref. */
function markdown(page: Record<string, unknown>): string {
  const elements = Array.isArray(page['elements']) ? page['elements'].map(record) : []
  const lines = elements.map((e) => `- [${String(e['ref'])}] ${String(e['tag'])}${typeof e['type'] === 'string' ? ` (${e['type']})` : ''} ${String(e['label'])}${typeof e['href'] === 'string' ? ` <${e['href']}>` : ''}`)
  return `# ${String(page['title'])}\n${String(page['url'])}\n\n${String(page['text'])}\n\n## Elements\n${lines.join('\n')}\n`
}

function integer(input: Record<string, unknown>, key: string): number {
  const value = input[key]
  const parsed = typeof value === 'number' ? value : typeof value === 'string' ? Number(value) : NaN
  if (!Number.isInteger(parsed)) throw new Error(`${key} must be a whole number.`)
  return parsed
}

/** Runs the browser tool `name` with the agent's `parameters` and answers JSON text. */
export async function runAgentBrowserTool(tabs: AgentBrowserTabs, name: string, parameters: unknown): Promise<string> {
  const input = record(parameters)
  const listed = () => ({ tabs: tabs.list().map((tab) => ({ id: tab.id, url: tab.url, title: tab.title, owner: tab.owner, active: tab.isActive })) })
  /** The tab a call names, or the active one. */
  const tab = (): string => {
    const all = tabs.list()
    const named = typeof input['tab'] === 'string' && input['tab'] ? input['tab'] : ''
    if (!named) {
      const active = all.find((entry) => entry.isActive)
      if (!active) throw new Error('No tab is open.')
      return active.id
    }
    if (!all.some((entry) => entry.id === named)) throw new Error(`No tab ${named}. Call browser_tabs for the open tabs.`)
    return named
  }
  /** Once a loading page has finished (Electron's `did-stop-loading`), where the tab is. */
  const settled = async (id: string) => {
    const contents = tabs.view(id)?.webContents
    if (contents && !contents.isDestroyed() && contents.isLoading()) {
      await new Promise<void>((done) => { contents.once('did-stop-loading', () => done()); contents.once('destroyed', () => done()) })
    }
    const current = tabs.list().find((entry) => entry.id === id)
    if (!current) throw new Error(`Tab ${id} closed.`)
    return { tab: id, url: current.url, title: current.title }
  }
  /** Runs `call` (a `ren.*` call) in the tab's page and returns what it answered. */
  const inPage = async (id: string, call: string): Promise<Record<string, unknown>> => {
    const contents = tabs.view(id)?.webContents
    if (!contents || contents.isDestroyed()) throw new Error("This tab shows one of Oubli's own pages. Use browser_navigate to go to a website.")
    const answer: unknown = await contents.executeJavaScript(`${PAGE_SCRIPT}\n${call}`)
    if (typeof answer !== 'string') throw new Error("The page couldn't be read.")
    const parsed = record(JSON.parse(answer))
    if (parsed['ok'] === false) throw new Error(typeof parsed['error'] === 'string' ? parsed['error'] : 'The page refused that.')
    return parsed
  }
  /** A real click where the element is on screen, or the element's own `click()` in a tab that isn't shown. */
  const click = async (id: string, ref: number) => {
    const view = tabs.view(id)
    if (view && tabs.displayed(id)) {
      const point = await inPage(id, `ren.point(${ref})`)
      const bounds = view.getBounds()
      const x = Math.round(Number(point['x']) * bounds.width)
      const y = Math.round(Number(point['y']) * bounds.height)
      view.webContents.sendInputEvent({ type: 'mouseDown', x, y, button: 'left', clickCount: 1 })
      view.webContents.sendInputEvent({ type: 'mouseUp', x, y, button: 'left', clickCount: 1 })
    } else {
      await inPage(id, `ren.click(${ref})`)
    }
    return settled(id)
  }

  switch (name) {
    case 'browser_tabs': return JSON.stringify(listed())
    case 'browser_open': return JSON.stringify(await settled(tabs.open(text(input, 'url'))))
    case 'browser_navigate': {
      return JSON.stringify(await settled(tabs.navigate(tab(), text(input, 'url'))))
    }
    case 'browser_back': case 'browser_forward': case 'browser_reload': {
      const id = tab()
      tabs.select(id)
      const moved = name === 'browser_back' ? tabs.back() : name === 'browser_forward' ? tabs.forward() : tabs.reload()
      if (!moved) throw new Error(`The tab can't ${name.slice('browser_'.length)}.`)
      return JSON.stringify(await settled(id))
    }
    case 'browser_select': {
      const id = tab()
      if (!tabs.select(id)) throw new Error(`Tab ${id} couldn't be selected.`)
      return JSON.stringify(listed())
    }
    case 'browser_close': {
      const id = tab()
      if (!input['tab'] && tabs.list().find((entry) => entry.id === id)?.owner !== 'agent') throw new Error('Oubli has no tab of its own to close. Name the tab to close one of the person\'s.')
      if (!tabs.close(id)) throw new Error(`Tab ${id} couldn't be closed.`)
      return JSON.stringify(listed())
    }
    case 'browser_read': {
      const id = tab()
      if (!tabs.view(id)) {
        const current = tabs.list().find((entry) => entry.id === id)
        return JSON.stringify({ tab: id, url: current?.url, title: current?.title, text: "One of Oubli's own pages. Use browser_navigate to go to a website." })
      }
      await settled(id)
      const page = markdown(await inPage(id, 'ren.read()'))
      return JSON.stringify({ tab: id, page })
    }
    case 'browser_click': return JSON.stringify(await click(tab(), integer(input, 'ref')))
    case 'browser_type': {
      if (input['item'] !== undefined) throw new Error("The vault is on the phone: the desktop can't type a vault item.")
      const id = tab()
      const submit = input['submit'] === true
      await inPage(id, `ren.type(${integer(input, 'ref')}, ${JSON.stringify(typeof input['text'] === 'string' ? input['text'] : '')}, ${submit})`)
      return JSON.stringify(submit ? await settled(id) : { tab: id })
    }
    case 'browser_scroll': {
      const id = tab()
      await inPage(id, `ren.scroll(${input['direction'] === 'up' ? -1 : 1})`)
      return JSON.stringify({ tab: id })
    }
    default: throw new Error(`Unknown browser tool ${name}.`)
  }
}
