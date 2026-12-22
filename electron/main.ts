import { app, BaseWindow, BrowserWindow, clipboard, contentTracing, desktopCapturer, globalShortcut, ipcMain, Menu, NativeImage, nativeImage, nativeTheme, net, powerMonitor, powerSaveBlocker, protocol, safeStorage, screen, session, shell, systemPreferences, Tray, utilityProcess, WebContentsView } from 'electron'
import { spawn, type ChildProcess } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { appendFile, mkdir, open, readFile, writeFile } from 'node:fs/promises'
import { createServer, type Server } from 'node:http'
import { enableCompileCache } from 'node:module'
import { extname, join, normalize, sep } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import {
  registerElectronPlaywrightMcp,
  setActiveWebContentsSupplier,
  setTabController,
  setUserTakeover,
  type AutomationTab,
} from 'electron-playwright-mcp'
import { CURSOR_SVG, CURSOR_TIP } from '../src/lib/agent-cursor'
import { normalizeApiBaseUrl } from '../src/lib/api-origin'
import { internalTitleForUrl } from '../src/lib/internal-routes'
import {
  SINGLE_SPLIT_STATE,
  SPLIT_PANE_GAP_PX,
  SPLIT_PANE_HEADER_HEIGHT,
  SPLIT_SHELL_PADDING_PX,
  SPLIT_VIEWPORT_INSET_PX,
  SPLIT_VIEWPORT_RADIUS_PX,
  applySplitLayout,
  computeSplitLayoutBounds,
  getSlotForTab,
  getSplitTabIds,
  isTabInSplit,
  isTabSplitDetached,
  positionToSplitSlot,
  removeTabFromSplit,
  selectTabInSplit,
  splitTabIntoZone,
  toSplitSummary,
  type SplitDropZone,
  type SplitLayoutPreset,
  type SplitState,
} from '../src/lib/tab-split'
import { runAgentBrowserTool, type AgentBrowserTabs } from './agent-browser'
import { ContextSurface, contextSurfaceEntry, type ContextSurfaceSnapshot } from './context-surface'
import { startMcpAppSandboxServer, type McpAppSandboxServerHandle } from './mcp-app-sandbox'
import { getOverlaySession, originOf, OVERLAY_PARTITION } from './overlay-session'
import { RepairSurface, surfaceEntry, type RepairSurfaceState } from './repair-surface'
import { ScreenAccessSurface } from './screen-access-surface'
import { SplitDropSurface } from './split-drop-surface'
import { applyWindowMaterial } from './window-material'

const __filename = fileURLToPath(import.meta.url)
const __dirname = join(__filename, '..')
const RENDERER_INDEX_PATH = normalize(join(__dirname, '../renderer/index.html'))

const APP_SCHEME = 'ron-app'
const APP_ORIGIN = `${APP_SCHEME}://shell`
protocol.registerSchemesAsPrivileged([{
  scheme: APP_SCHEME,
  privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true, codeCache: true },
}])

const DISABLE_GPU = process.env['ELECTRON_DISABLE_GPU'] === '1'
app.enableSandbox()
app.commandLine.appendSwitch('disable-features', 'SpareRendererForSitePerProcess')
app.commandLine.appendSwitch('remote-debugging-address', '127.0.0.1')
if (DISABLE_GPU) {
  app.disableHardwareAcceleration()
  app.commandLine.appendSwitch('disable-gpu')
  app.commandLine.appendSwitch('disable-gpu-compositing')
  app.commandLine.appendSwitch('disable-software-rasterizer')
} else if (process.platform === 'linux') {
  app.commandLine.appendSwitch('ignore-gpu-blocklist')
}

// Oubli.app keeps the profile `npm run electron:dev` uses (cookies, tabs, sign-in) and is one app with it.
app.setPath('userData', join(app.getPath('appData'), 'ronbrowser-rebuilt'))
enableCompileCache(join(app.getPath('userData'), 'main-compile-cache'))
const singleInstance = app.requestSingleInstanceLock()
if (!singleInstance) app.exit(0)
const ELECTRON_PORT = Number(process.env["ELECTRON_PLAYWRIGHT_MCP_ELECTRON_PORT"]) || 3000
const PLAYWRIGHT_PORT = Number(process.env["ELECTRON_PLAYWRIGHT_MCP_PLAYWRIGHT_PORT"]) || 8931
const CDP_PORT = Number(process.env["ELECTRON_PLAYWRIGHT_MCP_CDP_PORT"]) || 9222
// Single source of truth for the automation session. The MCP cookie/storage tools resolve
// their session via session.fromPartition(SESSION_PARTITION), so every WebContentsView tab
// MUST be created with this same partition or those tools read the wrong store.
const SESSION_PARTITION = 'persist:default'
const CHROME_HEIGHT = 88
// The navigation drawer was replaced by a left sidebar (2026 redesign). The IPC
// still exists for older renderers; a renderer that never reports it reserves 0.
const COLLAPSED_DRAWER_HEIGHT = 0
let agentPanelWidth = 420
let currentPanelMode: 'narrow' | 'wide' | 'fullscreen' = 'narrow'
let drawerHeight = COLLAPSED_DRAWER_HEIGHT
let chromeHeight = CHROME_HEIGHT
let rightSideInset = 0
let hasExplicitSideInset = false
let isShellMounted = true
// Width (CSS px) of the persistent left sidebar; 0 when it is closed.
let sidebarWidth = 0
let userTakeoverActive = false
let takeoverBreadcrumbs: Array<{ url: string; title: string }> = []

function recordTakeoverBreadcrumb(url: string, title: string) {
  if (!userTakeoverActive || !url || url === 'about:blank') return
  const last = takeoverBreadcrumbs[takeoverBreadcrumbs.length - 1]
  if (last && last.url === url) {
    last.title = title || last.title
    return
  }
  takeoverBreadcrumbs.push({ url, title: title || url })
  if (takeoverBreadcrumbs.length > 20) takeoverBreadcrumbs.shift()
}

type InterestMenuPayload = {
  interests: Array<{ id: string; label: string; category: string }>
  stories: Array<{
    id: string
    title: string
    url?: string | undefined
    interestId: string
    interestLabel: string
    category: string
  }>
  agents: Array<{
    id: string
    name: string
    description: string
    interestId: string
    interestLabel: string
    category: string
  }>
}

type InterestAction =
  | { type: 'open-graph' }
  | { type: 'select'; id: string; label: string; category: string }
  | { type: 'story'; interestId: string; interestLabel: string; category: string; url?: string | undefined }
  | { type: 'agent'; name: string; description: string; interestLabel: string }

let interestMenu: InterestMenuPayload = { interests: [], stories: [], agents: [] }

function sendInterestAction(action: InterestAction): void {
  mainWindow?.webContents.send('interests:action', action)
}

/** An item the user chose to add to their Oubli context from a page's context menu. */
type ContextAddPayload = { kind: 'selection' | 'link' | 'image' | 'video' | 'screenshot'; title: string; url: string; text?: string }

function sendContextAdd(payload: ContextAddPayload): void {
  mainWindow?.webContents.send('context:add', payload)
}

let mainWindow: BrowserWindow | null = null
let currentTheme: 'light' | 'dark' | 'glass' | 'system' = 'light'
let lastMaterialKey = ''
let isAgentPanelOpen = false
let powerPaused = false
let onBattery = false
let thermalThrottled = false
const isSevereThermal = (s: string) => s === 'serious' || s === 'critical'
const currentImagePolicy = (): 'animate' | 'animateOnce' | 'noAnimation' =>
  powerPaused || thermalThrottled ? 'noAnimation' : onBattery ? 'animateOnce' : 'animate'
const syncPowerPolicy = () => tabsManager.applyPowerPolicy(currentImagePolicy())

// Initialize the automation server (this appends the remote-debugging-port command-line switch synchronously)
const mcpPromise = singleInstance
  ? registerElectronPlaywrightMcp({
      electronPort: ELECTRON_PORT,
      playwrightPort: PLAYWRIGHT_PORT,
      remoteDebuggingPort: CDP_PORT,
      sessionPartition: SESSION_PARTITION,
      requireApproval: false,
    })
  : null

function matchesEntry(rawUrl: string, entry: { url?: string; file?: string }): boolean {
  if (!rawUrl) return false
  if (entry.url) {
    const base = entry.url.replace(/\/$/, '')
    if (!rawUrl.startsWith(base)) return false
    const next = rawUrl.charCodeAt(base.length)
    return Number.isNaN(next) || next === 47 || next === 63 || next === 35
  }
  try {
    const parsed = new URL(rawUrl)
    return Boolean(entry.file) && parsed.protocol === 'file:' && normalize(fileURLToPath(parsed)) === normalize(entry.file!)
  } catch {
    return false
  }
}

/** Oubli's own page in the main window or, on the same page and preload, in the shortcut's prompt window. */
function validateIpcSender(
  frame: Electron.WebFrameMain | null,
  target = frame && frame === quickAgentWindow?.webContents.mainFrame ? quickAgentWindow : mainWindow,
): boolean {
  if (!frame || !target || target.isDestroyed() || target.webContents.isDestroyed()) return false
  if (frame !== target.webContents.mainFrame) return false
  const devUrl = process.env['ELECTRON_RENDERER_URL']
  return matchesEntry(frame.url, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })
}

function isAllowedTabUrl(raw: string, allowLocalHtml = false): boolean {
  if (raw === 'about:blank' || raw.startsWith('ron://')) return true
  try {
    const { protocol, pathname } = new URL(raw)
    if (protocol === 'http:' || protocol === 'https:') return true
    return allowLocalHtml && protocol === 'file:' && /\.x?html?$/i.test(pathname) && existsSync(fileURLToPath(raw))
  } catch {
    return false
  }
}

function isProtectedFrameOrigin(rawUrl: string): boolean {
  try {
    const { hostname } = new URL(rawUrl)
    return (
      hostname === 'localhost' ||
      hostname === '127.0.0.1' ||
      hostname === '[::1]' ||
      hostname.endsWith('.supabase.co') ||
      /^(accounts\.google|github|login\.)/.test(hostname)
    )
  } catch {
    return true
  }
}

function isYouTubeEmbedUrl(rawUrl: string): boolean {
  return rawUrl.startsWith('https://www.youtube.com/embed/') ||
    rawUrl.startsWith('https://www.youtube-nocookie.com/embed/')
}

const ALLOWED_MAC_PANES = new Set(['Privacy_ScreenCapture', 'Privacy_Camera', 'Privacy_Microphone'])
async function safeOpenExternal(rawUrl: string): Promise<boolean> {
  try {
    const parsed = new URL(rawUrl)
    if (parsed.protocol === 'x-apple.systempreferences:') {
      if (process.platform !== 'darwin' || parsed.pathname !== 'com.apple.preference.security' || !ALLOWED_MAC_PANES.has(parsed.search.slice(1))) {
        return false
      }
      await shell.openExternal(parsed.href)
      return true
    }
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') return false
    await shell.openExternal(parsed.href)
    return true
  } catch {
    return false
  }
}

const runInIsolatedWorld = (wc: Electron.WebContents, code: string): Promise<unknown> =>
  wc.executeJavaScriptInIsolatedWorld(1001, [{ code }])

function lockDownSession(ses: Electron.Session): void {
  ses.setPermissionCheckHandler(() => false)
  ses.setPermissionRequestHandler((_wc, _p, cb) => cb(false))
  ses.setDevicePermissionHandler(() => false)
  ses.setDisplayMediaRequestHandler((_req, cb) => { try { cb({}) } catch {} })
  ses.setUSBProtectedClassesHandler(({ protectedClasses }) => protectedClasses)
  if (process.platform === 'win32' || process.platform === 'linux') {
    ses.setBluetoothPairingHandler((_details, cb) => cb({ confirmed: false }))
  }
  ses.on('select-hid-device', (event, _d, cb) => { event.preventDefault(); cb() })
  ses.on('select-serial-port', (event, _p, _wc, cb) => { event.preventDefault(); cb('') })
  ses.on('select-usb-device', (event, _d, cb) => { event.preventDefault(); cb() })
}

app.on('session-created', lockDownSession)
app.on('web-contents-created', (_event, wc) => {
  wc.on('will-attach-webview', (event) => event.preventDefault())
  wc.on('select-bluetooth-device', (event, _list, cb) => { event.preventDefault(); cb('') })
  wc.on('will-redirect', (event) => {
    if (wc === mainWindow?.webContents || wc === quickAgentWindow?.webContents) {
      const devUrl = process.env['ELECTRON_RENDERER_URL']
      if (!matchesEntry(event.url, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) event.preventDefault()
      return
    }
    if (wc.session === session.fromPartition(OVERLAY_PARTITION)) {
      event.preventDefault()
      return
    }
    if (!isAllowedTabUrl(event.url)) event.preventDefault()
  })
})

async function ensureMacMediaAccess(kind: 'microphone' | 'camera'): Promise<{ status: string; granted: boolean }> {
  if (process.platform !== 'darwin') return { status: 'granted', granted: true }
  let status = systemPreferences.getMediaAccessStatus(kind)
  if (status === 'not-determined') {
    const granted = await systemPreferences.askForMediaAccess(kind)
    status = granted ? 'granted' : systemPreferences.getMediaAccessStatus(kind)
  }
  return { status, granted: status === 'granted' }
}

function getShellZoomFactor(): number {
  if (!mainWindow || mainWindow.isDestroyed() || mainWindow.webContents.isDestroyed()) return 1
  return mainWindow.webContents.getZoomFactor() || 1
}

function calculateWebContentsViewBounds(): { x: number; y: number; width: number; height: number } {
  if (!mainWindow || mainWindow.isDestroyed()) return { x: 0, y: CHROME_HEIGHT + drawerHeight, width: 800, height: 600 }
  const [windowWidth = 0, windowHeight = 0] = mainWindow.getContentSize()
  // The chrome reports its layout in CSS pixels; the WebContentsView is placed in
  // window DIPs. Websites render across 100% of the shell width (zero interestInset column);
  // the Context Widget floats above via ContextSurface.
  const zoom = getShellZoomFactor()
  const effectiveRightCss = hasExplicitSideInset ? rightSideInset : (isAgentPanelOpen ? agentPanelWidth : 0)
  const rightReserve = Math.ceil(Math.max(0, effectiveRightCss) * zoom)
  const left = Math.ceil(sidebarWidth * zoom)
  const top = Math.ceil((chromeHeight + drawerHeight) * zoom)
  return {
    x: left,
    y: top,
    width: Math.max(0, windowWidth - left - rightReserve),
    height: Math.max(0, windowHeight - top),
  }
}

function calculateChromeBounds(): { x: number; y: number; width: number; height: number } {
  if (!mainWindow || mainWindow.isDestroyed()) return { x: 0, y: 0, width: 800, height: CHROME_HEIGHT }
  const [windowWidth = 0] = mainWindow.getContentSize()
  const zoom = getShellZoomFactor()
  const left = Math.ceil(sidebarWidth * zoom)
  const height = Math.ceil((chromeHeight + drawerHeight) * zoom)
  return { x: left, y: 0, width: Math.max(0, windowWidth - left), height }
}

function setBoundsIfChanged(view: WebContentsView, next: Electron.Rectangle): void {
  const cur = view.getBounds()
  if (cur.x !== next.x || cur.y !== next.y || cur.width !== next.width || cur.height !== next.height) {
    view.setBounds(next)
  }
}

const viewRadii = new WeakMap<WebContentsView, number>()
function setRadiusIfChanged(view: WebContentsView, r: number): void {
  if (viewRadii.get(view) === r) return
  viewRadii.set(view, r)
  view.setBorderRadius(r)
}

function updateWebContentsViewBounds(): void {
  contextSurface.syncZoom()
  splitDropSurface.syncZoom()
  tabsManager.updateActiveViewBounds()
}

/**
 * Global chrome shortcuts. They must work while a website (a WebContentsView)
 * has keyboard focus, where the renderer never sees the keydown, so they are
 * read from `before-input-event` on the shell and on every tab view:
 *   ⌘/Ctrl+J  Ask Oubli (with the page selection when there is one)
 *   ⌘/Ctrl+K  Search (opens the sidebar and focuses its search field)
 *   ⌘/Ctrl+\  Toggle the sidebar
 *   ⌘/Ctrl+L  Focus the address bar
 *   ⌘/Ctrl+T  New tab on Oubli Home (the search page)
 */
type ChromeShortcut = 'ask-ron' | 'search' | 'toggle-sidebar' | 'focus-url' | 'new-tab'

function chromeShortcutFor(input: Electron.Input): ChromeShortcut | null {
  if (input.type !== 'keyDown' || input.isAutoRepeat || input.shift || input.alt) return null
  const mod = process.platform === 'darwin' ? input.meta && !input.control : input.control && !input.meta
  if (!mod) return null
  switch (input.key.toLowerCase()) {
    case 'j': return 'ask-ron'
    case 'k': return 'search'
    case '\\': return 'toggle-sidebar'
    case 'l': return 'focus-url'
    case 't': return 'new-tab'
    default: return null
  }
}

function sendChromeShortcut(shortcut: ChromeShortcut, page?: WebContentsView): void {
  if (!mainWindow || mainWindow.isDestroyed()) return
  const shell = mainWindow.webContents
  const deliver = (payload: { shortcut: ChromeShortcut; selectionText?: string; sourceUrl?: string }) => {
    if (shell.isDestroyed()) return
    // Toggling the sidebar leaves keyboard focus on the page; the others move it into the chrome.
    if (payload.shortcut !== 'toggle-sidebar') shell.focus()
    shell.send('chrome:shortcut', payload)
  }
  if (shortcut !== 'ask-ron' || !page || page.webContents.isDestroyed()) {
    deliver({ shortcut })
    return
  }
  const sourceUrl = page.webContents.getURL()
  void page.webContents.executeJavaScriptInIsolatedWorld(1001, [{
    code: '(window.getSelection()?.toString() || "").trim().slice(0, 16000)',
  }]).then((selected: unknown) => {
    deliver({ shortcut, selectionText: typeof selected === 'string' ? selected : '', sourceUrl })
  }).catch(() => deliver({ shortcut, sourceUrl }))
}

function attachChromeShortcuts(
  contents: Electron.WebContents,
  pageOrSupplier?: WebContentsView | (() => WebContentsView | undefined),
): void {
  contents.on('before-input-event', (event, input) => {
    const shortcut = chromeShortcutFor(input)
    if (!shortcut) return
    event.preventDefault()
    const page = typeof pageOrSupplier === 'function' ? pageOrSupplier() : pageOrSupplier
    sendChromeShortcut(shortcut, page)
  })
}

/** Electron `webContents` `context-menu` — same actions as the native-page React menu. */
function attachPageContextMenu(tab: TabRecord): void {
  const view = tab.view
  if (!view) return
  view.webContents.on('before-mouse-event', (_event, mouse) => {
    if (mouse.type !== 'mouseUp' || mouse.button !== 'left' || mouse.clickCount !== 2) return
    const sourceUrl = view.webContents.getURL()
    // Let Chromium finish selecting the word before reading it in an isolated world.
    setImmediate(() => {
      if (!mainWindow?.isFocused() || view.webContents.isDestroyed() || tabsManager.activeTabId !== tab.id) return
      void view.webContents.executeJavaScriptInIsolatedWorld(1001, [{ code: `(() => {
        const selection = window.getSelection();
        const node = selection?.anchorNode;
        const element = node?.nodeType === Node.ELEMENT_NODE ? node : node?.parentElement;
        if (document.activeElement?.matches('input, textarea') || document.activeElement?.isContentEditable ||
            element?.closest('input, textarea') || element?.isContentEditable) return '';
        return (selection?.toString() || '').trim().slice(0, 16000);
      })()` }]).then((selected: unknown) => {
        if (!mainWindow || view.webContents.isDestroyed() || tabsManager.activeTabId !== tab.id ||
            view.webContents.getURL() !== sourceUrl || typeof selected !== 'string' || !selected) return
        const bounds = view.getBounds()
        const x = Math.round(bounds.x + mouse.x)
        const y = Math.round(bounds.y + mouse.y)
        const ask = (mode: 'text' | 'voice') => () => {
          if (view.webContents.isDestroyed() || tabsManager.activeTabId !== tab.id ||
              view.webContents.getURL() !== sourceUrl) return
          mainWindow?.webContents.send('agent:ask-ron', { selectionText: selected, sourceUrl, x, y, mode })
        }
        Menu.buildFromTemplate([{
          label: 'Ask Oubli about selection',
          submenu: [{ label: 'Text', click: ask('text') }, { label: 'Voice', click: ask('voice') }],
        }]).popup({ window: mainWindow, x, y })
      }).catch(() => { /* Navigation can destroy the frame before selection is read. */ })
    })
  })
  view.webContents.on('context-menu', (_event, params) => {
    if (!mainWindow || view.webContents.isDestroyed()) return
    if (tabsManager.activeTabId !== tab.id && tabsManager.isTabDisplayed(tab.id)) {
      tabsManager.switch(tab.id)
    }
    const selection = params.selectionText.trim()
    const template: Electron.MenuItemConstructorOptions[] = []
    if (selection && params.editFlags.canCopy) {
      template.push({
        label: 'Copy',
        accelerator: 'CmdOrCtrl+C',
        click: () => view.webContents.copy(),
      })
      template.push({
        label: 'Copy as Markdown',
        click: () => clipboard.writeText(`\`${selection}\``),
      })
    }
    if (selection && params.editFlags.canCut) {
      template.push({
        label: 'Cut',
        accelerator: 'CmdOrCtrl+X',
        click: () => view.webContents.cut(),
      })
    }
    if (params.editFlags.canPaste) {
      template.push({
        label: 'Paste',
        accelerator: 'CmdOrCtrl+V',
        click: () => view.webContents.paste(),
      })
    }
    template.push({ type: 'separator' })
    // "Add to Oubli context": the shell renderer saves the item (POST /context/items) and tells the Context Agent.
    const pageUrl = tab.url || view.webContents.getURL()
    const pageTitle = tab.title || view.webContents.getTitle()
    const contextItems: Electron.MenuItemConstructorOptions[] = []
    if (selection) contextItems.push({ label: 'Highlighted text', click: () => sendContextAdd({ kind: 'selection', title: pageTitle, text: selection, url: pageUrl }) })
    if (params.linkURL && /^https?:/i.test(params.linkURL)) contextItems.push({ label: 'Link', click: () => sendContextAdd({ kind: 'link', title: params.linkText?.trim() || params.linkURL, url: params.linkURL }) })
    if (params.mediaType === 'image' && /^https?:/i.test(params.srcURL)) contextItems.push({ label: 'Image', click: () => sendContextAdd({ kind: 'image', title: params.titleText?.trim() || params.altText?.trim() || `Image from ${pageTitle}`, url: params.srcURL, text: `Image on ${pageUrl}` }) })
    if (params.mediaType === 'video' && /^https?:/i.test(params.srcURL || pageUrl)) contextItems.push({ label: 'Video', click: () => sendContextAdd({ kind: 'video', title: `Video from ${pageTitle}`, url: /^https?:/i.test(params.srcURL) ? params.srcURL : pageUrl, text: `Video on ${pageUrl}` }) })
    if (/^https?:/i.test(pageUrl)) contextItems.push({ label: 'This page', click: () => sendContextAdd({ kind: 'link', title: pageTitle, url: pageUrl }) })
    contextItems.push({ label: 'Screenshot of this page', click: () => sendContextAdd({ kind: 'screenshot', title: pageTitle, url: pageUrl }) })
    template.push({ label: 'Add to Oubli context', submenu: contextItems })
    const askRen = (mode: 'text' | 'voice') => () => {
      const bounds = view.getBounds()
      mainWindow?.webContents.send('agent:ask-ron', {
        selectionText: selection,
        sourceUrl: tab.url || view.webContents.getURL(),
        x: bounds.x + params.x,
        y: bounds.y + params.y,
        mode,
      })
    }
    template.push({ label: 'Ask Oubli', submenu: [{ label: 'Text', click: askRen('text') }, { label: 'Voice', click: askRen('voice') }] })
    if (interestMenu.interests.length > 0) {
      const stories: Electron.MenuItemConstructorOptions[] = interestMenu.stories.map((story) => ({
        label: story.title.length > 64 ? `${story.title.slice(0, 61)}…` : story.title,
        click: () => sendInterestAction({
          type: 'story',
          interestId: story.interestId,
          interestLabel: story.interestLabel,
          category: story.category,
          url: story.url,
        }),
      }))
      const agents: Electron.MenuItemConstructorOptions[] = interestMenu.agents.map((agent) => ({
        label: agent.name,
        click: () => sendInterestAction({
          type: 'agent',
          name: agent.name,
          description: agent.description,
          interestLabel: agent.interestLabel,
        }),
      }))
      template.push({
        label: 'Your Interests',
        submenu: [
          { label: 'Interest Graph', click: () => sendInterestAction({ type: 'open-graph' }) },
          { type: 'separator' },
          { label: 'Latest Stories', enabled: false },
          ...(stories.length > 0 ? stories : [{ label: 'No stories yet', enabled: false }]),
          { type: 'separator' },
          { label: 'Suggested Agents', enabled: false },
          ...(agents.length > 0 ? agents : [{ label: 'No agents yet', enabled: false }]),
        ],
      })
    }
    const bounds = view.getBounds()
    Menu.buildFromTemplate(template).popup({
      window: mainWindow,
      x: Math.round(bounds.x + params.x),
      y: Math.round(bounds.y + params.y),
    })
  })
}

interface TabRecord {
  id: string
  url: string
  title: string
  favicon?: string | undefined
  isExternal: boolean
  /** Who opened the tab: the person, or an agent (Oubli's own tabs, which never take the person's screen). */
  owner: 'user' | 'agent'
  view?: WebContentsView | undefined
  allowBackgroundAudio?: boolean | undefined
}

function defaultInternalTitle(url: string): string {
  return internalTitleForUrl(url)
}

/** Oubli's own tabs live in this hidden window while they are not on screen: a page in a hidden window keeps
 *  rendering (CDP input, screenshots, `capturePage`) where a view in no window does not load at all, and it can
 *  never take the person's focus. Shown views move to the main window and back (a view has one parent). */
let agentHostWindow: BaseWindow | null = null
const focusEmulated = new WeakSet<Electron.WebContents>()

function hostAgentView(view: WebContentsView, size: { width: number; height: number }, mute: boolean): void {
  if (!agentHostWindow || agentHostWindow.isDestroyed()) {
    agentHostWindow = new BaseWindow({ show: false, focusable: false, skipTaskbar: true, width: size.width, height: size.height })
  }
  const [width = 0, height = 0] = agentHostWindow.getContentSize()
  if (width !== size.width || height !== size.height) agentHostWindow.setContentSize(size.width, size.height)
  if (!agentHostWindow.contentView.children.includes(view)) agentHostWindow.contentView.addChildView(view)
  setBoundsIfChanged(view, { x: 0, y: 0, width: size.width, height: size.height })
  const wc = view.webContents
  if (wc.isDestroyed()) return
  if (mute) wc.setAudioMuted(true)
  wc.setBackgroundThrottling(false)
  if (focusEmulated.has(wc)) return
  focusEmulated.add(wc)
  // The page behaves as the focused one (Playwright's way for pages that are not in front).
  try {
    if (!wc.debugger.isAttached()) wc.debugger.attach('1.3')
    void wc.debugger.sendCommand('Emulation.setFocusEmulationEnabled', { enabled: true }).catch(() => undefined)
  } catch {}
}

function closeAgentHost(): void {
  if (agentHostWindow && !agentHostWindow.isDestroyed()) agentHostWindow.destroy()
  agentHostWindow = null
}

class TabsManager {
  private tabs = new Map<string, TabRecord>()
  private order: string[] = []
  private _activeTabId: string | null = null
  private splitState: SplitState = SINGLE_SPLIT_STATE
  private htmlFullscreenTabId: string | null = null
  private programmaticFocusTargetId: string | null = null
  private programmaticFocusTimer: NodeJS.Timeout | null = null
  private tabsDirty = false
  private lastSplitMode: SplitState['mode'] = 'single'
  private lastExternalSingleMode: boolean | null = null
  /** The tab agents act on: one of Oubli's own tabs, or one of the person's when an agent is asked to work there. */
  private agentTabId: string | null = null
  /** Oubli's tab shown beside the person's while they watch it (Watch Oubli), and the split it replaced. */
  private watchedTabId: string | null = null
  private splitBeforeWatch: SplitState | null = null

  get activeTabId() { return this._activeTabId }
  /** Where agents work: their own current tab, or else the person's active tab. */
  get agentTarget(): TabRecord | undefined {
    return (this.agentTabId ? this.tabs.get(this.agentTabId) : undefined) ?? this.activeTab
  }
  get activeTab(): TabRecord | undefined { return this._activeTabId ? this.tabs.get(this._activeTabId) : undefined }
  get split(): SplitState { return this.splitState }
  get(id: string): TabRecord | undefined { return this.tabs.get(id) }

  applyPowerPolicy(policy: 'animate' | 'animateOnce' | 'noAnimation'): void {
    for (const tab of this.tabs.values()) {
      if (tab.view && !tab.view.webContents.isDestroyed()) {
        tab.view.webContents.setImageAnimationPolicy(policy)
      }
    }
  }

  isTabDisplayed(id: string): boolean {
    if (!isShellMounted || !this.tabs.has(id)) return false
    if (this.htmlFullscreenTabId && this.tabs.get(this.htmlFullscreenTabId)?.isExternal) {
      return id === this.htmlFullscreenTabId
    }
    if (this.splitState.mode === 'single') {
      return id === this._activeTabId
    }
    return isTabInSplit(this.splitState, id)
  }

  list() {
    return this.order.map(id => {
      const t = this.tabs.get(id)!
      const splitPane = getSlotForTab(this.splitState, id)
      return {
        id: t.id,
        url: t.url,
        title: t.title,
        favicon: t.favicon,
        isActive: id === this._activeTabId,
        owner: t.owner,
        isAgentCurrent: id === this.agentTabId,
        isLoading: t.owner === 'agent' && Boolean(t.view && !t.view.webContents.isDestroyed() && t.view.webContents.isLoading()),
        isWatched: id === this.watchedTabId && isTabInSplit(this.splitState, id),
        isDisplayed: this.isTabDisplayed(id),
        isSplitDetached: isTabSplitDetached(this.splitState, id),
        splitPane,
      }
    })
  }

  /** Rule 6: `visible` = true iff the tab's external WebContentsView is attached to `mainWindow.contentView`. */
  isVisible(id: string): boolean {
    const t = this.tabs.get(id)
    if (!t || !t.isExternal || !this.isTabDisplayed(id)) return false
    return Boolean(t.view && mainWindow && !mainWindow.isDestroyed() && mainWindow.contentView.children.includes(t.view))
  }

  focusActiveSurface(): void {
    const tab = this.activeTab
    if (tab) this.focusVisibleSurface(tab)
  }

  create(clientTabId?: string, url = 'ron://home', allowLocalHtml = false, owner: TabRecord['owner'] = 'user'): TabRecord {
    const safeUrl = isAllowedTabUrl(url, allowLocalHtml) ? url : 'about:blank'
    const id = clientTabId || `tab-${Date.now()}`
    const isExternal = !safeUrl.startsWith('ron://') && safeUrl !== 'about:blank'
    const record: TabRecord = {
      id,
      url: safeUrl,
      title: isExternal ? 'New Tab' : defaultInternalTitle(safeUrl),
      isExternal,
      owner,
    }
    this.tabs.set(id, record)
    this.order.push(id)

    if (record.isExternal) {
      this.ensureView(record)
      if (owner === 'agent') hostAgentView(record.view!, calculateWebContentsViewBounds(), true)
      record.view!.webContents.loadURL(safeUrl)
    }

    if (!this._activeTabId && owner === 'user') this.switch(id)
    this.emitTabsUpdated()
    return record
  }

  /** Opens one of Oubli's own tabs, in the background, and makes it the one agents work on. */
  createAgentTab(url: string): TabRecord {
    const record = this.create(undefined, url, false, 'agent')
    if (!record.view) {
      // An internal or blank address: agents still get a page to attach to.
      this.ensureView(record)
      hostAgentView(record.view!, calculateWebContentsViewBounds(), true)
      void record.view!.webContents.loadURL('about:blank')
    }
    this.setAgentTarget(record.id)
    return record
  }

  /** Points agents at a tab without changing what the person sees; Watch Oubli follows Oubli's own tabs. */
  setAgentTarget(id: string): boolean {
    const tab = this.tabs.get(id)
    if (!tab) return false
    this.agentTabId = id
    if (this.watchedTabId && tab.owner === 'agent' && this.watchedTabId !== id) this.watch(id)
    else this.syncVisibleViews()
    this.emitTabsUpdated()
    return true
  }

  /** An agent's address: its own tab goes there; one of the person's tabs stays put and Oubli opens its own. */
  agentNavigate(url: string): TabRecord {
    const target = this.agentTarget
    if (!target || target.owner === 'user') return this.createAgentTab(url)
    this.navigateTab(target.id, url, false)
    return target
  }

  /** Back, forward or reload in the agents' tab, never switching the person's. */
  agentHistory(direction: 'back' | 'forward' | 'reload'): boolean {
    const wc = this.agentTarget?.view?.webContents
    if (!wc || wc.isDestroyed()) return false
    if (direction === 'reload') { wc.reload(); return true }
    const history = wc.navigationHistory
    if (direction === 'back' ? !history.canGoBack() : !history.canGoForward()) return false
    if (direction === 'back') history.goBack()
    else history.goForward()
    return true
  }

  /** Watch Oubli: the person's tab on the left, Oubli's tab on the right; `null` puts the person's layout back. */
  watch(agentTabId: string | null): boolean {
    if (agentTabId === null) {
      if (!this.watchedTabId) return true
      const previous = this.splitBeforeWatch
      this.watchedTabId = null
      this.splitBeforeWatch = null
      this.splitState = previous && getSplitTabIds(previous).every((id) => this.tabs.has(id)) ? previous : SINGLE_SPLIT_STATE
    } else {
      const agentTab = this.tabs.get(agentTabId)
      const userTabId = this.activeTab?.owner === 'user'
        ? this.activeTab.id
        : [...this.order].reverse().find((id) => this.tabs.get(id)?.owner === 'user')
      if (!agentTab || agentTab.owner !== 'agent' || !userTabId) return false
      if (!this.watchedTabId) this.splitBeforeWatch = this.splitState
      this.watchedTabId = agentTabId
      this.splitState = { mode: 'split-2', panes: { left: userTabId, right: agentTabId }, groupedSlot: 'left' }
      this._activeTabId = userTabId
    }
    this.syncVisibleViews()
    this.emitTabsUpdated()
    this.emitSplitUpdated()
    return true
  }

  private clearAgentCursorFrom(tabId: string | null): void {
    if (!tabId) return
    const prev = this.tabs.get(tabId)
    void clearAgentCursor(prev?.view?.webContents)
  }

  syncVisibleViews(options?: { focusActive?: boolean }): void {
    if (!mainWindow || mainWindow.isDestroyed()) return
    const contentView = mainWindow.contentView

    let visibleIds: Set<string>
    if (!isShellMounted) {
      visibleIds = new Set()
    } else if (this.htmlFullscreenTabId && this.tabs.get(this.htmlFullscreenTabId)?.isExternal) {
      visibleIds = new Set([this.htmlFullscreenTabId])
    } else if (this.splitState.mode === 'single') {
      visibleIds = this._activeTabId ? new Set([this._activeTabId]) : new Set()
    } else {
      visibleIds = new Set(getSplitTabIds(this.splitState))
    }

    const contentArea = calculateWebContentsViewBounds()
    for (const existing of this.tabs.values()) {
      const shouldAttach = visibleIds.has(existing.id) && existing.isExternal
      // Oubli's tab is heard while the person watches it.
      if (existing.view && shouldAttach && existing.owner === 'agent' && !existing.view.webContents.isDestroyed()) {
        existing.view.webContents.setAudioMuted(false)
      }
      // Oubli's tabs, and a tab of the person's that Oubli is working in, keep running off screen.
      if (existing.view && !shouldAttach && (existing.owner === 'agent' || existing.id === this.agentTabId)) {
        hostAgentView(existing.view, contentArea, existing.owner === 'agent')
        continue
      }
      if (existing.view && !shouldAttach) {
        if (agentHostWindow && !agentHostWindow.isDestroyed() && agentHostWindow.contentView.children.includes(existing.view)) {
          agentHostWindow.contentView.removeChildView(existing.view)
        }
        if (!existing.view.webContents.isDestroyed()) {
          existing.view.webContents.setBackgroundThrottling(true)
          if (!existing.allowBackgroundAudio && !existing.view.webContents.isCurrentlyAudible()) {
            existing.view.webContents.setAudioMuted(true)
          } else {
            existing.allowBackgroundAudio = true
          }
        }
        if (contentView.children.includes(existing.view)) {
          contentView.removeChildView(existing.view)
        }
      }
    }

    const zoom = getShellZoomFactor()

    if (isShellMounted) {
      if (this.htmlFullscreenTabId && visibleIds.has(this.htmlFullscreenTabId)) {
        const fsTab = this.tabs.get(this.htmlFullscreenTabId)
        if (fsTab?.isExternal) {
          this.ensureView(fsTab)
          const [windowWidth = 0, windowHeight = 0] = mainWindow.getContentSize()
          if (!fsTab.view!.webContents.isDestroyed()) {
            fsTab.view!.webContents.setAudioMuted(false)
            setRadiusIfChanged(fsTab.view!, 0)
            setBoundsIfChanged(fsTab.view!, { x: 0, y: 0, width: windowWidth, height: windowHeight })
          }
          if (!contentView.children.includes(fsTab.view!)) {
            contentView.addChildView(fsTab.view!, 0)
          }
        }
      } else if (this.splitState.mode === 'single') {
        const tab = this.activeTab
        if (tab?.isExternal) {
          this.ensureView(tab)
          if (!tab.view!.webContents.isDestroyed()) {
            tab.view!.webContents.setAudioMuted(false)
            setRadiusIfChanged(tab.view!, 0)
            setBoundsIfChanged(tab.view!, contentArea)
          }
          if (!contentView.children.includes(tab.view!)) {
            contentView.addChildView(tab.view!, 0)
          }
        }
      } else {
        const paneHeaderDip = Math.round(SPLIT_PANE_HEADER_HEIGHT * zoom)
        const gapDip = Math.max(1, Math.round(SPLIT_PANE_GAP_PX * zoom))
        const shellPaddingDip = Math.round(SPLIT_SHELL_PADDING_PX * zoom)
        const viewportInsetDip = Math.round(SPLIT_VIEWPORT_INSET_PX * zoom)
        const viewportRadiusDip = Math.max(0, Math.round(SPLIT_VIEWPORT_RADIUS_PX * zoom))
        const panes = computeSplitLayoutBounds(contentArea, this.splitState, paneHeaderDip, gapDip, {
          shellPaddingDip,
          viewportInsetDip,
        })
        for (const pane of panes) {
          const tab = this.tabs.get(pane.tabId)
          if (!tab?.isExternal) continue
          this.ensureView(tab)
          if (!tab.view!.webContents.isDestroyed()) {
            tab.view!.webContents.setAudioMuted(false)
            setRadiusIfChanged(tab.view!, viewportRadiusDip)
            setBoundsIfChanged(tab.view!, pane.webContentsBounds)
          }
          if (!contentView.children.includes(tab.view!)) {
            contentView.addChildView(tab.view!, 0)
          }
        }
      }
    }

    repairSurface.layout()
    contextSurface.layout()
    splitDropSurface.layout()
    if (this.lastSplitMode !== this.splitState.mode) {
      this.lastSplitMode = this.splitState.mode
      syncWindowMaterial()
    }

    const externalSingleMode = this.splitState.mode === 'single' && Boolean(this.activeTab?.isExternal)
    if (this.lastExternalSingleMode !== externalSingleMode && !mainWindow.webContents.isDestroyed()) {
      this.lastExternalSingleMode = externalSingleMode
      mainWindow.webContents.send('browser:external-mode', externalSingleMode)
    }

    if (options?.focusActive && this.activeTab && isShellMounted) {
      this.focusVisibleSurface(this.activeTab)
    }
  }

  switch(id: string): boolean {
    const tab = this.tabs.get(id)
    if (!mainWindow || !tab) return false

    if (this._activeTabId && this._activeTabId !== id) {
      this.clearAgentCursorFrom(this._activeTabId)
    }

    this.splitState = selectTabInSplit(this.splitState, id)
    this._activeTabId = id
    this.syncVisibleViews({ focusActive: true })
    retargetFrameStreams()

    mainWindow.webContents.send('browser:url-changed', tab.url)
    this.emitTabsUpdated()
    this.emitSplitUpdated()
    return true
  }

  splitTab(tabId: string, zone: SplitDropZone, source: 'strip' | 'pane' = 'strip') {
    if (!this.tabs.has(tabId)) return { success: false, split: this.splitState }
    const prevActive = this._activeTabId
    const res = splitTabIntoZone(this.splitState, tabId, zone, this.order, this._activeTabId, source)
    this.splitState = res.state
    if (res.activeTabId && this.tabs.has(res.activeTabId)) {
      if (prevActive && prevActive !== res.activeTabId) this.clearAgentCursorFrom(prevActive)
      this._activeTabId = res.activeTabId
    }
    this.syncVisibleViews({ focusActive: true })
    if (this.activeTab) {
      mainWindow?.webContents.send('browser:url-changed', this.activeTab.url)
    }
    this.emitTabsUpdated()
    this.emitSplitUpdated()
    return { success: true, split: this.splitState }
  }

  applySplit(options: { layout: SplitLayoutPreset; tabIds?: string[] | undefined }): SplitState {
    const prevActive = this._activeTabId
    const res = applySplitLayout(this.splitState, {
      layout: options.layout,
      tabIds: options.tabIds,
      activeTabId: this._activeTabId,
      orderedTabIds: this.order,
    })
    this.splitState = res.state
    if (res.activeTabId && this.tabs.has(res.activeTabId)) {
      if (prevActive && prevActive !== res.activeTabId) this.clearAgentCursorFrom(prevActive)
      this._activeTabId = res.activeTabId
    }
    this.syncVisibleViews({ focusActive: true })
    if (this.activeTab) {
      mainWindow?.webContents.send('browser:url-changed', this.activeTab.url)
    }
    this.emitTabsUpdated()
    this.emitSplitUpdated()
    return this.splitState
  }

  unsplitTab(tabId?: string, all = false) {
    if (all || !tabId || tabId === this.watchedTabId) {
      this.watchedTabId = null
      this.splitBeforeWatch = null
    }
    const prevActive = this._activeTabId
    if (all || !tabId) {
      this.splitState = SINGLE_SPLIT_STATE
    } else {
      const removed = removeTabFromSplit(this.splitState, tabId)
      this.splitState = removed.state
      if (
        this._activeTabId === tabId &&
        removed.survivingActiveTabId &&
        this.tabs.has(removed.survivingActiveTabId)
      ) {
        this.clearAgentCursorFrom(prevActive)
        this._activeTabId = removed.survivingActiveTabId
      }
    }
    this.syncVisibleViews({ focusActive: true })
    if (this.activeTab) {
      mainWindow?.webContents.send('browser:url-changed', this.activeTab.url)
    }
    this.emitTabsUpdated()
    this.emitSplitUpdated()
    return { success: true, split: this.splitState }
  }

  close(id: string): boolean {
    const idx = this.order.indexOf(id)
    const tab = this.tabs.get(id)
    if (idx === -1 || !tab) return false

    if (this.htmlFullscreenTabId === id) {
      this.htmlFullscreenTabId = null
    }

    if (tab.view && !tab.view.webContents.isDestroyed()) {
      try { tab.view.webContents.close() } catch {}
    }

    if (mainWindow && tab.view && mainWindow.contentView.children.includes(tab.view)) {
      mainWindow.contentView.removeChildView(tab.view)
    }

    this.tabs.delete(id)
    this.order.splice(idx, 1)
    if (this.agentTabId === id) this.agentTabId = null
    if (this.watchedTabId && (this.watchedTabId === id || tab.owner === 'user' && isTabInSplit(this.splitState, id))) {
      this.watchedTabId = null
      this.splitBeforeWatch = null
    }

    const removed = removeTabFromSplit(this.splitState, id)
    this.splitState = removed.state

    if (this._activeTabId === id) {
      // The person's screen goes to another of their tabs, never to one of Oubli's.
      const isUsers = (candidate: string | null | undefined): candidate is string =>
        Boolean(candidate && this.tabs.get(candidate)?.owner === 'user')
      const nextId =
        (isUsers(removed.survivingActiveTabId) ? removed.survivingActiveTabId : null) ||
        this.order.slice(idx).find(isUsers) ||
        this.order.slice(0, idx).reverse().find(isUsers) ||
        null
      this._activeTabId = null
      if (nextId) {
        this.switch(nextId)
        return true
      }
      if (this.tabs.size > 0) {
        this.create(undefined, 'ron://home')
        return true
      }
      this.syncVisibleViews()
    } else {
      this.syncVisibleViews()
    }

    this.emitTabsUpdated()
    this.emitSplitUpdated()
    return true
  }

  navigateTab(tabId: string, url: string, focusIfActive = false, allowLocalHtml = false) {
    const tab = this.tabs.get(tabId)
    if (!tab) return { success: false, isExternal: false, url }
    if (!isAllowedTabUrl(url, allowLocalHtml)) return { success: false, isExternal: false, url }
    const isActive = this._activeTabId === tab.id
    tab.url = url
    tab.isExternal = !url.startsWith('ron://') && url !== 'about:blank'

    if (tab.isExternal) {
      this.ensureView(tab)
      this.syncVisibleViews({ focusActive: focusIfActive && isActive })
      tab.view!.webContents.loadURL(url)
      this.emitTabsUpdated()
      if (isActive) mainWindow?.webContents.send('browser:url-changed', tab.url)
      return { success: true, isExternal: true, url }
    } else {
      if (this.htmlFullscreenTabId === tab.id) {
        this.htmlFullscreenTabId = null
      }
      if (mainWindow && tab.view && mainWindow.contentView.children.includes(tab.view)) {
        mainWindow.contentView.removeChildView(tab.view)
      }
      // Internal pages are rendered by the shell, not the previous website.
      // Discard that hidden target so MCP cannot report/click it behind Home.
      if (tab.view) {
        if (!tab.view.webContents.isDestroyed()) tab.view.webContents.close()
        tab.view = undefined
      }
      tab.title = defaultInternalTitle(url)
      this.syncVisibleViews({ focusActive: focusIfActive && isActive })
      this.emitTabsUpdated()
      if (isActive) mainWindow?.webContents.send('browser:url-changed', tab.url)
      return { success: true, isExternal: false, url }
    }
  }

  navigateActive(url: string) {
    if (!this._activeTabId) {
      const created = this.create(undefined, url)
      return { success: true, isExternal: created.isExternal, url: created.url }
    }
    return this.navigateTab(this._activeTabId, url, true)
  }

  goBackActive() {
    const tab = this.activeTab
    if (tab?.view?.webContents.navigationHistory.canGoBack()) { tab.view.webContents.navigationHistory.goBack(); return true }
    return false
  }

  goForwardActive() {
    const tab = this.activeTab
    if (tab?.view?.webContents.navigationHistory.canGoForward()) { tab.view.webContents.navigationHistory.goForward(); return true }
    return false
  }

  canGoBackActive() {
    const tab = this.activeTab
    if (tab?.view && !tab.view.webContents.isDestroyed()) {
      return tab.view.webContents.navigationHistory.canGoBack()
    }
    return false
  }

  canGoForwardActive() {
    const tab = this.activeTab
    if (tab?.view && !tab.view.webContents.isDestroyed()) {
      return tab.view.webContents.navigationHistory.canGoForward()
    }
    return false
  }

  reloadActive() {
    const tab = this.activeTab
    if (tab?.view) { tab.view.webContents.reload(); return true }
    return false
  }

  private ensureView(tab: TabRecord) {
    if (tab.view) return
    tab.view = new WebContentsView({
      webPreferences: {
        partition: SESSION_PARTITION,
        nodeIntegration: false,
        contextIsolation: true,
        sandbox: true,
        backgroundThrottling: tab.owner === 'user',
        autoplayPolicy: 'document-user-activation-required',
        safeDialogs: true,
        plugins: true,
      }
    })
    tab.view.webContents.setImageAnimationPolicy(currentImagePolicy())
    tab.view.webContents.on('audio-state-changed', ({ audible }) => {
      if (!audible && !this.isTabDisplayed(tab.id)) {
        tab.allowBackgroundAudio = false
        if (tab.view && !tab.view.webContents.isDestroyed()) tab.view.webContents.setAudioMuted(true)
      }
    })
    tab.view.webContents.on('will-navigate', (event) => {
      if (!isAllowedTabUrl(event.url)) event.preventDefault()
    })

    const syncNavigation = (url: string) => {
      tab.url = url
      const external = !url.startsWith('ron://') && url !== 'about:blank'
      if (external && !tab.isExternal) {
        tab.isExternal = true
        tab.title = 'New Tab'
        this.syncVisibleViews({ focusActive: this._activeTabId === tab.id })
      }
      recordTakeoverBreadcrumb(url, tab.title)
      this.emitTabsUpdated()
      if (this._activeTabId === tab.id) mainWindow?.webContents.send('browser:url-changed', url)
    }
    tab.view.webContents.on('did-navigate', (_, url) => syncNavigation(url))
    if (tab.owner === 'agent') {
      // Oubli's tab group shows when its page is loading.
      tab.view.webContents.on('did-start-loading', () => this.emitTabsUpdated())
      tab.view.webContents.on('did-stop-loading', () => this.emitTabsUpdated())
    }
    tab.view.webContents.on('did-navigate-in-page', (_, url, isMainFrame) => {
      if (isMainFrame) syncNavigation(url)
    })
    tab.view.webContents.on('did-finish-load', () => {
      if (this._activeTabId === tab.id) {
        mainWindow?.webContents.send('browser:navigation-complete', tab.url)
      }
    })
    tab.view.webContents.on('did-fail-load', (_event, errorCode, errorDescription, validatedURL, isMainFrame) => {
      // Ignore ERR_ABORTED (-3) triggered by rapid navigation redirects.
      if (isMainFrame && errorCode !== -3 && this._activeTabId === tab.id) {
        mainWindow?.webContents.send('browser:navigation-error', {
          errorCode,
          errorDescription,
          url: validatedURL || tab.url,
        })
      }
    })
    tab.view.webContents.on('render-process-gone', (_event, details) => {
      if (details.reason !== 'clean-exit' && this._activeTabId === tab.id) {
        mainWindow?.webContents.send('browser:navigation-error', {
          errorCode: details.exitCode || -1,
          errorDescription: `Tab renderer exited (${details.reason})`,
          url: tab.url,
        })
      }
    })
    tab.view.webContents.on('enter-html-full-screen', () => {
      // One of Oubli's pages fills the window only while the person watches it.
      if (tab.owner === 'agent' && !this.isTabDisplayed(tab.id)) return
      this.htmlFullscreenTabId = tab.id
      this.syncVisibleViews()
    })
    tab.view.webContents.on('leave-html-full-screen', () => {
      if (this.htmlFullscreenTabId === tab.id) {
        this.htmlFullscreenTabId = null
        this.syncVisibleViews()
      }
    })

    // window.open / target=_blank from page or automation: open as a real app
    // tab (chrome-managed), never a detached BrowserWindow.
    tab.view.webContents.setWindowOpenHandler(({ url }) => {
      if (isAllowedTabUrl(url) && /^https?:\/\//i.test(url)) {
        if (tab.owner === 'agent') {
          this.createAgentTab(url)
        } else {
          const created = this.create(undefined, url)
          this.switch(created.id)
        }
      }
      return { action: 'deny' }
    })
    // Electron webContents `focus` fires when user focus moves between attached split
    // WebContentsViews in this window. Ignore late async focus ACKs from detached background
    // views or superseded programmatic switches so they never hijack `_activeTabId`.
    tab.view.webContents.on('focus', () => {
      // Oubli's pages act as focused (focus emulation), so their focus never moves the person's screen.
      if (
        tab.owner === 'agent' ||
        !isShellMounted ||
        !this.isTabDisplayed(tab.id) ||
        !mainWindow ||
        mainWindow.isDestroyed() ||
        !tab.view ||
        !mainWindow.contentView.children.includes(tab.view)
      ) {
        return
      }
      if (this.programmaticFocusTargetId && this.programmaticFocusTargetId !== tab.id) {
        return
      }
      if (this._activeTabId !== tab.id) this.switch(tab.id)
    })
    tab.view.webContents.on('page-title-updated', (_, title) => {
      tab.title = title
      recordTakeoverBreadcrumb(tab.url, title)
      this.emitTabsUpdated()
    })
    tab.view.webContents.on('page-favicon-updated', (_, favs) => {
      tab.favicon = Array.isArray(favs) ? favs[0] : undefined
      this.emitTabsUpdated()
    })
    attachPageContextMenu(tab)
    attachChromeShortcuts(tab.view.webContents, tab.view)
  }

  /** Create (if needed) and return the WebContentsView for a tab -- used by the
   *  automation supplier so MCP navigation always targets tab content, never
   *  the app shell. The view stays detached until a real URL loads; the
   *  did-navigate handler in ensureView attaches it under the chrome. */
  /** The tab's web page as it is; none for one of Oubli's own pages. */
  view(id: string): WebContentsView | undefined {
    const tab = this.tabs.get(id)
    return tab?.isExternal ? tab.view : undefined
  }

  materializeView(id: string): WebContentsView | undefined {
    const tab = this.tabs.get(id)
    if (!tab) return undefined
    this.ensureView(tab)
    // A never-loaded WebContentsView has no renderer or DevTools target; CDP calls against it hang. Give automation a real about:blank document to attach to.
    if (tab.view && tab.view.webContents.getURL() === '') { void tab.view.webContents.loadURL('about:blank') }
    return tab.view
  }

  updateActiveViewBounds() {
    this.syncVisibleViews()
  }

  activeInternalPaneBounds(): { x: number; y: number; width: number; height: number } | null {
    const active = this.activeTab
    if (!active || active.isExternal || this.splitState.mode === 'single') return null
    const zoom = getShellZoomFactor()
    const panes = computeSplitLayoutBounds(
      calculateWebContentsViewBounds(),
      this.splitState,
      Math.round(SPLIT_PANE_HEADER_HEIGHT * zoom),
      Math.max(1, Math.round(SPLIT_PANE_GAP_PX * zoom)),
      {
        shellPaddingDip: Math.round(SPLIT_SHELL_PADDING_PX * zoom),
        viewportInsetDip: Math.round(SPLIT_VIEWPORT_INSET_PX * zoom),
      },
    )
    return panes.find((p) => p.tabId === active.id)?.cellBounds ?? null
  }

  emitTabsUpdated() {
    if (this.tabsDirty) return
    this.tabsDirty = true
    queueMicrotask(() => {
      this.tabsDirty = false
      mainWindow?.webContents.send('tabs:updated', this.list())
    })
  }

  emitSplitUpdated() {
    mainWindow?.webContents.send('tabs:split-updated', this.splitState)
  }

  /** Tab views belong to the main window. When it closes (macOS keeps the app
   *  alive), drop them so a dock reopen starts clean, exactly like a launch. */
  reset() {
    for (const tab of this.tabs.values()) {
      if (tab.view && !tab.view.webContents.isDestroyed()) {
        try { tab.view.webContents.close() } catch {}
      }
    }
    this.tabs.clear()
    this.order = []
    this._activeTabId = null
    this.agentTabId = null
    this.watchedTabId = null
    this.splitBeforeWatch = null
    closeAgentHost()
    this.splitState = SINGLE_SPLIT_STATE
    this.htmlFullscreenTabId = null
    this.programmaticFocusTargetId = null
    this.lastSplitMode = 'single'
    this.lastExternalSingleMode = null
    if (this.programmaticFocusTimer) {
      clearTimeout(this.programmaticFocusTimer)
      this.programmaticFocusTimer = null
    }
  }

  private focusVisibleSurface(tab: TabRecord) {
    if (!mainWindow || mainWindow.isDestroyed()) return
    this.programmaticFocusTargetId = tab.id
    if (this.programmaticFocusTimer) clearTimeout(this.programmaticFocusTimer)
    this.programmaticFocusTimer = setTimeout(() => {
      if (this.programmaticFocusTargetId === tab.id) {
        this.programmaticFocusTargetId = null
      }
      this.programmaticFocusTimer = null
    }, 80)
    if (tab.isExternal && tab.view && !tab.view.webContents.isDestroyed()) {
      tab.view.webContents.focus()
    } else if (!mainWindow.webContents.isDestroyed()) {
      mainWindow.webContents.focus()
    }
  }
}

const tabsManager = new TabsManager()

// Native repair surface (electron/repair-surface.ts): drawn above the tab views, fed by the shell
// renderer (`repair-surface:update`), its decisions relayed back to the shell (`repair-surface:action`).
const repairSurface = new RepairSurface({
  window: () => mainWindow,
  contentBounds: () => calculateWebContentsViewBounds(),
  onAction: (action) => mainWindow?.webContents.send('repair-surface:action', action),
  entry: () => surfaceEntry(process.env['ELECTRON_RENDERER_URL'], __dirname),
  preload: join(__dirname, 'repair-surface-preload.js'),
})

// Floats beside System Settings while macOS keeps Oubli from recording the screen (electron/screen-access-surface.ts).
const screenAccessSurface = new ScreenAccessSurface(join(__dirname, 'screen-access-preload.js'), () => renAppIconFile())

const contextSurface = new ContextSurface({
  window: () => mainWindow,
  contentBounds: () => calculateWebContentsViewBounds(),
  leftSidebarDip: () => Math.ceil(sidebarWidth * getShellZoomFactor()),
  zoomFactor: () => getShellZoomFactor(),
  isShellMounted: () => isShellMounted,
  entry: () => contextSurfaceEntry(process.env['ELECTRON_RENDERER_URL'], __dirname),
  preload: join(__dirname, 'context-surface-preload.js'),
  attachShortcuts: (wc) => attachChromeShortcuts(wc, () => tabsManager.activeTab?.view),
  openExternalTab: (url) => {
    tabsManager.switch(tabsManager.create(undefined, url).id)
  },
  focusActiveBrowserSurface: () => tabsManager.focusActiveSurface(),
  onOrbClearanceChanged: (clearanceDip) => repairSurface.setOrbClearance(clearanceDip),
  onOpenSignIn: () => {
    mainWindow?.webContents.send('context-surface:open-sign-in')
  },
})

const splitDropSurface = new SplitDropSurface({
  window: () => mainWindow,
  contentBounds: () => calculateWebContentsViewBounds(),
  chromeBounds: () => calculateChromeBounds(),
  leftSidebarDip: () => Math.ceil(sidebarWidth * getShellZoomFactor()),
  zoomFactor: () => getShellZoomFactor(),
  splitMode: () => tabsManager.split.mode,
  isDark: () =>
    currentTheme === 'dark' ||
    ((currentTheme === 'system' || currentTheme === 'glass') && nativeTheme.shouldUseDarkColors),
})

// Registered after `tabsManager` is initialized. The supplier is invoked lazily on every
// automation call, so it always resolves the *current* active tab: all playwright_* tools
// therefore act on the real WebContentsView the user is looking at.
//
// The app shell (mainWindow.webContents) is NEVER returned: navigating it would
// replace the entire React chrome -- header, toolbar, and agent panel -- with
// the target page. When the active tab is internal (ron://home has no view
// yet), a tab view is materialized on demand so automation navigates *content*
// exactly like a user navigation, with the chrome persisting above it.
setActiveWebContentsSupplier(() => {
  const target = tabsManager.agentTarget
  if (target?.view && !target.view.webContents.isDestroyed()) {
    return target.view.webContents
  }
  if (target?.owner === 'agent') {
    const view = tabsManager.materializeView(target.id)
    if (view) return view.webContents
  }
  // The person's tab shows one of Oubli's own pages, or there is no tab: the agent opens its own tab.
  const created = tabsManager.createAgentTab('about:blank')
  const view = tabsManager.materializeView(created.id)
  if (view) return view.webContents
  throw new Error('No active WebContents available for automation')
})

/** Every tab as agents see it: `active` is the tab they work on, `owner` says whose it is ('user' is the person's). */
function automationTabs(): AutomationTab[] {
  const targetId = tabsManager.agentTarget?.id
  return tabsManager.list().map((tab, index) => ({
    id: tab.id,
    index,
    url: tab.url,
    title: tab.title,
    owner: tab.owner,
    active: tab.id === targetId,
    visible: tab.owner === 'agent' ? Boolean(tabsManager.view(tab.id)) : tabsManager.isVisible(tab.id),
    inSplit: Boolean(tab.splitPane),
    pane: tab.splitPane ?? null,
  }))
}

function tabByIndexOrId(index?: number, id?: string, fallbackActive = false): AutomationTab {
  const listed = automationTabs()
  if (id) {
    const match = listed.find((tab) => tab.id === id)
    if (!match) throw new Error(`No tab with id ${id}`)
    return match
  }
  if (typeof index === 'number') {
    const match = listed[index]
    if (!match) throw new Error(`No tab at index ${index}`)
    return match
  }
  if (fallbackActive) {
    const match = listed.find((tab) => tab.active)
    if (!match) throw new Error('No active tab')
    return match
  }
  throw new Error('Provide index or id')
}

// Every playwright tab/page action goes through TabsManager — the chrome strip.
setTabController({
  list: () => automationTabs(),
  create: (url) => {
    const record = tabsManager.createAgentTab(url || 'about:blank')
    const created = automationTabs().find((tab) => tab.id === record.id)
    if (!created) throw new Error('Failed to create tab')
    return created
  },
  select: ({ index, id }) => {
    const tab = tabByIndexOrId(index, id)
    if (!tabsManager.setAgentTarget(tab.id)) throw new Error('Failed to switch tab')
    const selected = automationTabs().find((entry) => entry.id === tab.id)
    if (!selected) throw new Error('Failed to switch tab')
    return selected
  },
  close: ({ index, id }) => {
    const tab = tabByIndexOrId(index, id, true)
    if (!tabsManager.close(tab.id)) throw new Error('Failed to close tab')
    return { tabs: automationTabs() }
  },
  navigate: ({ url, direction }) => {
    if (url) {
      tabsManager.agentNavigate(url)
    } else if (direction === 'back') {
      if (!tabsManager.agentHistory('back')) throw new Error('Cannot go back')
    } else if (direction === 'forward') {
      if (!tabsManager.agentHistory('forward')) throw new Error('Cannot go forward')
    } else if (direction === 'reload') {
      if (!tabsManager.agentHistory('reload')) throw new Error('Cannot reload')
    } else {
      throw new Error('Provide url or direction')
    }
    const active = automationTabs().find((tab) => tab.active)
    if (!active) throw new Error('No active tab after navigate')
    return active
  },
  getSplit: () => toSplitSummary(tabsManager.split),
  split: ({ index, id, position, layout, tabIds }) => {
    if (layout) {
      tabsManager.applySplit({ layout, tabIds })
    } else {
      const listed = automationTabs()
      if (listed.length < 2) {
        throw new Error('Cannot split tabs: at least 2 open tabs are required.')
      }
      const target =
        id !== undefined || index !== undefined
          ? tabByIndexOrId(index, id)
          : listed.find((t) => !t.active) || listed[0]
      if (!target) {
        throw new Error('Cannot split tabs: no target tab available.')
      }
      const slot = positionToSplitSlot(position ?? 'right')
      tabsManager.splitTab(target.id, slot, 'strip')
    }
    return {
      split: toSplitSummary(tabsManager.split),
      tabs: automationTabs(),
    }
  },
  unsplit: ({ index, id, all }) => {
    if (all || (id === undefined && index === undefined)) {
      tabsManager.unsplitTab(undefined, true)
    } else {
      const target = tabByIndexOrId(index, id)
      tabsManager.unsplitTab(target.id, false)
    }
    return {
      split: toSplitSummary(tabsManager.split),
      tabs: automationTabs(),
    }
  },
})

// Browser behavior for "new tab": anything that materializes as a detached
// BrowserWindow (CDP /json/new from cdp_Open_a_new_tab, window.open escapes
// from automation contexts) is adopted as a real app tab -- the stray window
// is destroyed and its URL reopens inside TabsManager, under the chrome,
// with the agent panel untouched.
// `browser-window-created` fires synchronously inside the BrowserWindow
// constructor, i.e. before `mainWindow` is reassigned. Without this flag a
// reopened main window (or the shortcut's prompt window) is mistaken for a stray
// popup, hidden, destroyed, and "adopted" as a tab.
let creatingOwnWindow = false

app.on('browser-window-created', (_event, win) => {
  if (creatingOwnWindow || ScreenAccessSurface.creating || !mainWindow || win === mainWindow) return
  const wc = win.webContents
  if ((wc.getType() as string) === 'devtools') return

  let adopted = false
  const adopt = (url: string) => {
    if (adopted) return
    adopted = true
    if (!win.isDestroyed()) win.destroy()
    if (!mainWindow || mainWindow.isDestroyed()) return
    tabsManager.createAgentTab(isAllowedTabUrl(url) ? url : 'about:blank')
  }
  // Hide immediately so the stray window never flashes over the app.
  try { win.hide() } catch {}
  wc.once('did-finish-load', () => adopt(wc.getURL()))
  wc.once('did-fail-load', () => adopt(wc.getURL()))
})

async function createWindow() {
  // Start MCP servers without blocking initial window creation & first paint.
  void mcpPromise?.catch((err) => console.error('MCP server startup error:', err))

  let win: BrowserWindow
  creatingOwnWindow = true
  try {
    win = new BrowserWindow({
      title: 'Oubli',
      width: 1400,
      height: 900,
      minWidth: 800,
      minHeight: 600,
      show: false,
      frame: false, // Frameless UI
      titleBarStyle: 'hidden', // Hidden native title bar
      // Traffic lights centred in the 44px top chrome row.
      trafficLightPosition: { x: 16, y: 15 },
      transparent: true,
      backgroundColor: '#00000000',
      // No `vibrancy` here: the renderer's `set-theme` call picks the material once the
      // page has loaded (Glass: setVibrancy, see electron/window-material.ts). Keep the
      // material active when the window loses focus, or the glass turns into an opaque
      // grey every time another app is in front.
      visualEffectState: 'active',
      webPreferences: {
        preload: join(__dirname, 'preload.js'),
        nodeIntegration: false,
        contextIsolation: true,
        sandbox: true,
        v8CacheOptions: 'bypassHeatCheck',
      }
    })
  } finally {
    creatingOwnWindow = false
  }
  mainWindow = win
  attachChromeShortcuts(win.webContents)
  // window.open / target=_blank from the browser chrome itself (links in project pages, issue
  // descriptions, citations): a new app tab, never a detached BrowserWindow. Only web pages open.
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//i.test(url)) tabsManager.switch(tabsManager.create(undefined, url).id)
    return { action: 'deny' }
  })
  // Electron security checklist §13 (limit navigation): the chrome window only ever shows the app. A frame in
  // it that tries to take over the window (an unsandboxed PDF viewer frame whose link serves a page, a
  // `target=_top` link) is refused; a web link opens as an app tab instead, as window.open does above.
  win.webContents.on('will-navigate', (event) => {
    const devUrl = process.env['ELECTRON_RENDERER_URL']
    if (matchesEntry(event.url, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) return
    let url: URL
    try { url = new URL(event.url) } catch { event.preventDefault(); return }
    event.preventDefault()
    if (url.protocol === 'https:' || url.protocol === 'http:') tabsManager.switch(tabsManager.create(undefined, url.href).id)
  })

  const allowedPermissions = new Set([
    'media',
    'audioCapture',
    'videoCapture',
    'display-capture',
    'mediaKeySystem',
    'clipboard-read',
    'clipboard-sanitized-write',
    'fullscreen',
  ])

  win.webContents.session.setPermissionCheckHandler((webContents, permission, requestingOrigin, details) => {
    if (!webContents || webContents.id !== win.webContents.id) return false
    if (permission === 'fullscreen' && !details.isMainFrame && isYouTubeEmbedUrl(details.requestingUrl || requestingOrigin)) {
      return true
    }
    if (!details.isMainFrame) return false
    const devUrl = process.env['ELECTRON_RENDERER_URL']
    if (!matchesEntry(requestingOrigin, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) return false
    return allowedPermissions.has(permission)
  })

  win.webContents.session.setPermissionRequestHandler((webContents, permission, callback, details) => {
    if (webContents.id !== win.webContents.id || !allowedPermissions.has(permission)) {
      callback(false)
      return
    }
    if (permission === 'fullscreen' && !details.isMainFrame && isYouTubeEmbedUrl(details.requestingUrl)) {
      callback(true)
      return
    }
    const devUrl = process.env['ELECTRON_RENDERER_URL']
    if (!details.isMainFrame || !details.requestingUrl || !matchesEntry(details.requestingUrl, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) {
      callback(false)
      return
    }
    if (permission === 'media' && process.platform === 'darwin') {
      const mediaTypes = 'mediaTypes' in details && Array.isArray(details.mediaTypes) ? details.mediaTypes : ['audio', 'video']
      void (async () => {
        const micOk = !mediaTypes.includes('audio') || (await ensureMacMediaAccess('microphone')).granted
        const camOk = !mediaTypes.includes('video') || (await ensureMacMediaAccess('camera')).granted
        callback(micOk && camOk)
      })()
      return
    }
    callback(true)
  })

  // 1) Ensure embedded YouTube iframes inside the reader (`ron://read`) always send a valid HTTPS
  //    Referer even when the packaged app loads from `file://` (avoids YouTube player Error 153).
  // 2) Rewrite Sec-Fetch-Dest and framing headers ONLY on unprotected third-party subFrames
  //    (never on localhost, 127.0.0.1, Supabase, MCP App sandbox, or OAuth hosts).
  const SUBFRAME_FILTER: Electron.WebRequestFilter = {
    urls: ['*://*/*'],
    excludeUrls: ['http://localhost/*', 'http://127.0.0.1/*'],
    types: ['subFrame'],
  }
  win.webContents.session.webRequest.onBeforeSendHeaders(
    SUBFRAME_FILTER,
    (details, callback) => {
      const isYouTubeEmbed = isYouTubeEmbedUrl(details.url)
      const requestHeaders = { ...details.requestHeaders }
      if (isYouTubeEmbed) {
        const existing = requestHeaders['Referer'] || requestHeaders['referer'] || ''
        if (!existing || existing.startsWith('file:')) {
          delete requestHeaders['referer']
          requestHeaders['Referer'] = 'https://ren.local/'
        }
      }
      if (!isProtectedFrameOrigin(details.url)) {
        if (requestHeaders['Sec-Fetch-Dest'] === 'iframe') {
          requestHeaders['Sec-Fetch-Dest'] = 'document'
        } else if (requestHeaders['sec-fetch-dest'] === 'iframe') {
          requestHeaders['sec-fetch-dest'] = 'document'
        }
      }
      callback({ requestHeaders })
    },
  )

  win.webContents.session.webRequest.onHeadersReceived(
    SUBFRAME_FILTER,
    (details, callback) => {
      if (!details.responseHeaders || isProtectedFrameOrigin(details.url)) {
        callback(details.responseHeaders ? { responseHeaders: details.responseHeaders } : {})
        return
      }
      const responseHeaders: Record<string, string[]> = {}
      for (const [key, value] of Object.entries(details.responseHeaders)) {
        const lower = key.toLowerCase()
        if (lower === 'x-frame-options') continue
        if (lower === 'content-security-policy' && Array.isArray(value)) {
          const filtered = value
            .map((policy) => policy.replace(/(?:^|;)\s*frame-ancestors\b[^;]*/gi, '').replace(/^;\s*/, '').trim())
            .filter(Boolean)
          if (filtered.length > 0) responseHeaders[key] = filtered
          continue
        }
        if (value !== undefined) responseHeaders[key] = value
      }
      callback({ responseHeaders })
    },
  )

  // Lock down permissions on the untrusted web tab partition (`persist:default`)
  // so external sites cannot auto-grant camera, microphone, geolocation, MIDI, HID, or USB.
  const tabSession = session.fromPartition(SESSION_PARTITION)
  const cleanUa = tabSession.getUserAgent()
    .replace(/\s+Electron\/[^\s]+/g, '')
    .replace(/\s+ronbrowser-rebuilt\/[^\s]+/gi, '')
  tabSession.setUserAgent(cleanUa)
  if (process.platform !== 'darwin') {
    const locale = app.getLocale()
    const lang = tabSession.availableSpellCheckerLanguages.includes(locale) ? locale : 'en-US'
    tabSession.setSpellCheckerLanguages([lang])
  }
  const allowedTabPermissions = new Set(['fullscreen', 'clipboard-sanitized-write'])
  tabSession.setPermissionCheckHandler((_webContents, permission) => {
    return allowedTabPermissions.has(permission)
  })
  tabSession.setPermissionRequestHandler((_webContents, permission, callback) => {
    callback(allowedTabPermissions.has(permission))
  })

  win.webContents.session.setDisplayMediaRequestHandler((request, callback) => {
    const deny = () => {
      try { callback({}) } catch { /* Electron 39 rejects the renderer promise and may throw synchronously here. */ }
    }
    if (!request.userGesture || !validateIpcSender(request.frame) || request.frame !== win.webContents.mainFrame) {
      deny()
      return
    }
    void (async () => {
      try {
        const source = await pickScreenShareSource(win)
        if (source) callback({ video: source })
        else deny()
      } catch (error) {
        console.error('Screen sharing could not start:', error)
        deny()
      }
    })()
  })

  win.on('closed', () => {
    // Never keep a handle to a destroyed window: every `mainWindow?.` call
    // would otherwise throw "Object has been destroyed".
    if (mainWindow === win) {
      lastMaterialKey = ''
      repairSurface.update({ repair: null })
      contextSurface.reset()
      splitDropSurface.reset()
      mainWindow = null
      isAgentPanelOpen = false
      rightSideInset = 0
      hasExplicitSideInset = false
      sidebarWidth = 0
      chromeHeight = CHROME_HEIGHT
      drawerHeight = COLLAPSED_DRAWER_HEIGHT
      currentPanelMode = 'narrow'
      agentPanelWidth = 420
      isShellMounted = true
      tabsManager.reset()
    }
  })

  mainWindow.on('ready-to-show', () => {
    mainWindow?.show()
  })

  mainWindow.on('blur', () => {
    splitDropSurface.preview(null)
  })

  mainWindow.on('resize', () => {
    if (mainWindow && !mainWindow.isDestroyed() && currentPanelMode !== 'narrow') {
      const [windowWidth = 0] = mainWindow.getSize()
      const nextWidth = currentPanelMode === 'wide' ? Math.min(800, Math.floor(windowWidth * 0.5)) : windowWidth
      if (nextWidth !== agentPanelWidth) {
        agentPanelWidth = nextWidth
        if (!mainWindow.webContents.isDestroyed()) {
          mainWindow.webContents.send('browser:panel-mode-changed', { mode: currentPanelMode, width: agentPanelWidth })
        }
      }
    }
    updateWebContentsViewBounds()
  })

  if (process.env['ELECTRON_RENDERER_URL']) {
    mainWindow.loadURL(process.env['ELECTRON_RENDERER_URL'])
  } else {
    mainWindow.loadFile(join(__dirname, '../renderer/index.html'))
  }
}

/** Opens the prompt window from any app: Option+Space (Alt+Space on Windows and Linux). */
const QUICK_AGENT_SHORTCUT = 'Alt+Space'
const QUICK_AGENT_SIZE = { width: 720, height: 520 }
let quickAgentWindow: BrowserWindow | null = null
let quickAgentIdleTimer: NodeJS.Timeout | null = null
const clearQuickAgentIdle = () => {
  if (quickAgentIdleTimer) {
    clearTimeout(quickAgentIdleTimer)
    quickAgentIdleTimer = null
  }
}

/** Shows the prompt window centred in the upper part of the screen the pointer is on, and focuses its input. */
function showQuickAgent(win: BrowserWindow): void {
  clearQuickAgentIdle()
  const { workArea } = screen.getDisplayNearestPoint(screen.getCursorScreenPoint())
  win.setBounds({
    x: Math.round(workArea.x + (workArea.width - QUICK_AGENT_SIZE.width) / 2),
    y: Math.round(workArea.y + workArea.height / 5),
    ...QUICK_AGENT_SIZE,
  })
  win.show()
  win.focus()
  win.webContents.send('quick-agent:shown')
}

/**
 * The shortcut's prompt window (`src/QuickAgent.tsx`, `#quick`): the browser's prompt bar with its context,
 * agent and model pickers, floating above every app (full-screen ones included). A prompt goes to the main window's
 * Agent Panel. The window hides on blur/Escape and destroys after 60 s idle to reclaim its renderer process.
 */
function toggleQuickAgent(): void {
  const existing = quickAgentWindow
  if (existing && !existing.isDestroyed()) {
    if (existing.isVisible() && existing.isFocused()) existing.hide()
    else showQuickAgent(existing)
    return
  }
  creatingOwnWindow = true
  const win = new BrowserWindow({
    title: 'Ask Oubli',
    ...QUICK_AGENT_SIZE,
    show: false,
    frame: false,
    transparent: true,
    backgroundColor: '#00000000',
    hasShadow: false,
    resizable: false,
    movable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    alwaysOnTop: true,
    webPreferences: {
      preload: join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
    },
  })
  creatingOwnWindow = false
  quickAgentWindow = win
  win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true })
  win.on('blur', () => {
    win.hide()
    clearQuickAgentIdle()
    quickAgentIdleTimer = setTimeout(() => {
      if (!win.isDestroyed() && !win.isVisible()) win.destroy()
    }, 60_000)
  })
  win.on('closed', () => {
    clearQuickAgentIdle()
    if (quickAgentWindow === win) quickAgentWindow = null
  })
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }))
  win.webContents.on('will-navigate', (event) => event.preventDefault())
  win.once('ready-to-show', () => showQuickAgent(win))
  if (process.env['ELECTRON_RENDERER_URL']) void win.loadURL(`${process.env['ELECTRON_RENDERER_URL']}#quick`)
  else void win.loadFile(RENDERER_INDEX_PATH, { hash: 'quick' })
}

ipcMain.on('quick-agent:hide', (event) => {
  if (!validateIpcSender(event.senderFrame, quickAgentWindow)) return
  quickAgentWindow?.hide()
})

// The prompt goes to the main window's Agent Panel, which opens and answers it there.
ipcMain.handle('quick-agent:send', async (event, request: unknown) => {
  if (!validateIpcSender(event.senderFrame, quickAgentWindow)) throw new Error('Untrusted sender')
  quickAgentWindow?.hide()
  if (!mainWindow || mainWindow.isDestroyed()) await openMainWindow()
  const win = mainWindow
  if (!win || win.isDestroyed()) return
  if (win.isMinimized()) win.restore()
  win.show()
  win.focus()
  win.webContents.send('quick-agent:send', request)
})

/**
 * Screen share picker: the shell renderer draws it (`ScreenSharePicker.tsx`) from the screens and
 * windows `desktopCapturer` lists, with their thumbnails. The active page view sits above the shell, so it is
 * hidden while the picker is open and the shell shows a still of the page behind its scrim instead.
 */
interface ScreenShareSource { id: string; name: string; kind: 'screen' | 'window'; thumbnail: string; icon: string }
interface ScreenShareRequest {
  requestId: string
  sources: ScreenShareSource[]
  /** A still of the page view, in the shell's CSS pixels, drawn where the hidden view was. */
  backdrop: { image: string; x: number; y: number; width: number; height: number } | null
}

const screenShareChoices = new Map<string, (sourceId: string | null) => void>()

ipcMain.on('screen-share:chosen', (event, requestId: unknown, sourceId: unknown) => {
  if (!validateIpcSender(event.senderFrame) || !mainWindow || event.senderFrame !== mainWindow.webContents.mainFrame) return
  if (typeof requestId !== 'string') return
  const resolve = screenShareChoices.get(requestId)
  if (!resolve) return
  screenShareChoices.delete(requestId)
  resolve(typeof sourceId === 'string' ? sourceId : null)
})

async function pickScreenShareSource(win: BrowserWindow): Promise<Electron.DesktopCapturerSource | null> {
  if (process.platform === 'darwin' && systemPreferences.getMediaAccessStatus('screen') === 'denied') {
    // macOS lists no screen or window to an app it hasn't let record the screen; the switch is in this pane, and
    // the helper beside it holds Oubli's icon to drag into the list.
    await safeOpenExternal('x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture')
    await screenAccessSurface.show()
    return null
  }
  const listed = await desktopCapturer.getSources({ types: ['screen', 'window'], thumbnailSize: { width: 320, height: 200 }, fetchWindowIcons: true })
  if (!listed.length || win.isDestroyed()) return null
  const sources: ScreenShareSource[] = listed.map((source) => ({
    id: source.id,
    name: source.name,
    kind: source.id.startsWith('screen:') ? 'screen' : 'window',
    thumbnail: source.thumbnail.isEmpty() ? '' : `data:image/jpeg;base64,${source.thumbnail.toJPEG(65).toString('base64')}`,
    icon: source.appIcon && !source.appIcon.isEmpty() ? source.appIcon.toDataURL() : '',
  }))
  const page = tabsManager.activeTab?.view
  const shown = page && !page.webContents.isDestroyed() && win.contentView.children.includes(page) ? page : null
  const attachedChildren = [...win.contentView.children]
  let backdrop: ScreenShareRequest['backdrop'] = null
  if (shown) {
    try {
      const image = jpegDataUrl(await shown.webContents.capturePage(), { maxEdge: 1280, quality: 55 })
      const zoom = win.webContents.getZoomFactor() || 1
      const bounds = shown.getBounds()
      if (image) backdrop = { image, x: bounds.x / zoom, y: bounds.y / zoom, width: bounds.width / zoom, height: bounds.height / zoom }
    } catch {}
  }
  for (const child of attachedChildren) {
    try { child.setVisible(false) } catch {}
  }
  const requestId = randomUUID()
  let settle: (sourceId: string | null) => void = () => {}
  // A closed window or a reloaded shell never answers.
  const onClosed = () => settle(null)
  win.once('closed', onClosed)
  win.webContents.once('did-start-loading', onClosed)
  win.webContents.once('render-process-gone', onClosed)
  try {
    const chosen = await new Promise<string | null>((resolve) => {
      settle = resolve
      screenShareChoices.set(requestId, resolve)
      win.webContents.send('screen-share:choose', { requestId, sources, backdrop } satisfies ScreenShareRequest)
      win.focus()
    })
    return listed.find((source) => source.id === chosen) ?? null
  } finally {
    screenShareChoices.delete(requestId)
    if (!win.isDestroyed()) {
      win.removeListener('closed', onClosed)
      win.webContents.removeListener('did-start-loading', onClosed)
      win.webContents.removeListener('render-process-gone', onClosed)
    }
    for (const child of attachedChildren) {
      try { child.setVisible(true) } catch {}
    }
  }
}

// createWindow must complete before any tab work: TabsManager.attachIfActive/updateViewBounds/emitTabsUpdated
// all no-op when mainWindow is still null, which would leave the initial tab detached and invisible.
let openingMainWindow: Promise<void> | null = null
function openMainWindow(): Promise<void> {
  if (!openingMainWindow) {
    openingMainWindow = (async () => {
      await createWindow()
      tabsManager.create('tab-initial', 'ron://home')
      tabsManager.switch('tab-initial')
    })().finally(() => { openingMainWindow = null })
  }
  return openingMainWindow
}

// --- Oubli.app (electron-builder.config.js) ----------------------------------------------------------------------
// Packaged builds default to the custom privileged `ron-app://shell` protocol (no open localhost HTTP listener) with a
// one-time legacy `localStorage` migration from `http://localhost:5173`. Setting `RON_RENDERER_PROTOCOL=http` falls back
// to the off-main-thread `utilityProcess` renderer HTTP server (`electron/renderer-server.ts`).
const RENDERER_PORT = 5173
let rendererServerChild: Electron.UtilityProcess | null = null
let agentWorker: Electron.UtilityProcess | null = null
let agentTray: Tray | null = null
const flushSessions = () => {
  session.defaultSession.flushStorageData()
  session.fromPartition(SESSION_PARTITION).flushStorageData()
}

function serveRenderer(): Promise<string> {
  const child = utilityProcess.fork(
    join(__dirname, 'renderer-server.js'),
    [normalize(join(__dirname, '../renderer')), String(RENDERER_PORT)],
    { serviceName: 'Oubli Renderer Server', stdio: 'ignore' },
  )
  rendererServerChild = child
  return new Promise((resolve, reject) => {
    child.once('message', (url: string) => resolve(url))
    child.once('exit', (code) => {
      if (rendererServerChild === child) rendererServerChild = null
      reject(new Error(`renderer-server exited (${code})`))
    })
  })
}

function registerAppProtocol(): void {
  const root = normalize(join(__dirname, '../renderer'))
  const handler = async (request: Request): Promise<Response> => {
    let parsed: URL
    try {
      parsed = new URL(request.url)
    } catch {
      return new Response('Bad Request', { status: 400 })
    }
    if (parsed.hostname !== 'shell') return new Response('Not Found', { status: 404 })
    let pathname: string
    try {
      pathname = decodeURIComponent(parsed.pathname)
    } catch {
      return new Response('Bad Request', { status: 400 })
    }
    if (pathname === '/__migrate') {
      return new Response('<!doctype html><meta charset="utf-8">', {
        status: 200,
        headers: {
          'Content-Type': 'text/html; charset=utf-8',
          'Cache-Control': 'no-store',
          'X-Content-Type-Options': 'nosniff',
          'X-Frame-Options': 'DENY',
        },
      })
    }
    const file = normalize(join(root, pathname === '/' ? 'index.html' : pathname))
    if (extname(file) === '.map' || !file.startsWith(root + sep)) {
      return new Response('Not Found', { status: 404 })
    }
    try {
      const upstream = await net.fetch(pathToFileURL(file).href)
      const headers = new Headers(upstream.headers)
      headers.set('X-Content-Type-Options', 'nosniff')
      headers.set('Referrer-Policy', 'strict-origin-when-cross-origin')
      if (extname(file) === '.html') headers.set('X-Frame-Options', 'DENY')
      return new Response(upstream.body, { status: upstream.status, statusText: upstream.statusText, headers })
    } catch {
      return new Response('Not Found', { status: 404 })
    }
  }
  session.defaultSession.protocol.handle(APP_SCHEME, handler)
  getOverlaySession().protocol.handle(APP_SCHEME, handler)
}

async function migrateLegacyLocalStorage(): Promise<void> {
  const marker = join(app.getPath('userData'), 'ron-app-storage-migrated.json')
  if (existsSync(marker)) return
  const leveldbDir = join(app.getPath('userData'), 'Local Storage', 'leveldb')
  if (!existsSync(leveldbDir)) {
    await writeFile(marker, JSON.stringify({ migratedAt: new Date().toISOString(), keys: 0 })).catch(() => undefined)
    return
  }
  let entries: Array<[string, string]> = []
  let legacyChild: Electron.UtilityProcess | null = null
  const stopLegacy = () => {
    if (!legacyChild) return
    legacyChild.kill()
    if (rendererServerChild === legacyChild) rendererServerChild = null
    legacyChild = null
  }
  const work = async () => {
    const legacyUrl = await serveRenderer()
    legacyChild = rendererServerChild
    const reader = new BrowserWindow({
      show: false,
      webPreferences: { nodeIntegration: false, contextIsolation: true, sandbox: true },
    })
    try {
      await reader.loadURL(`${legacyUrl}/__migrate`)
      entries = (await reader.webContents.executeJavaScript('Object.entries(localStorage)')) as Array<[string, string]>
    } finally {
      if (!reader.isDestroyed()) reader.destroy()
      stopLegacy()
    }
    if (entries.length > 0) {
      const writer = new BrowserWindow({
        show: false,
        webPreferences: { nodeIntegration: false, contextIsolation: true, sandbox: true },
      })
      try {
        await writer.loadURL(`${APP_ORIGIN}/__migrate`)
        await writer.webContents.executeJavaScript(
          `(() => { for (const [k, v] of ${JSON.stringify(entries)}) { if (localStorage.getItem(k) === null) localStorage.setItem(k, v) } })()`,
        )
      } finally {
        if (!writer.isDestroyed()) writer.destroy()
      }
      session.defaultSession.flushStorageData()
    }
    await writeFile(marker, JSON.stringify({ migratedAt: new Date().toISOString(), keys: entries.length }))
  }
  let timer: NodeJS.Timeout | undefined
  try {
    await Promise.race([
      work(),
      new Promise<void>((resolve) => {
        timer = setTimeout(resolve, 5000)
        timer.unref()
      }),
    ])
  } catch (error) {
    console.warn('[storage-migration] skipped:', error)
  } finally {
    if (timer) clearTimeout(timer)
    stopLegacy()
  }
}

// Oubli runs on the server (VITE_API_BASE_URL). Oubli.app starts only Oubli desktop's link to Oubli's hub from the checkout it
// was built from (`renRepo`, electron-builder's extraMetadata): `agent/desktop_link.py` serves this window's browser
// tabs to the server's Oubli over FastMCP, the way the phone attaches, and runs no agent, shell or file tool. The link
// stops with Oubli.app and restarts with network-aware exponential backoff (2s -> 60s), paused during suspend. Its
// standard input is a pipe this process holds open: the system closes it when Oubli.app is gone without `will-quit`
// (crash, force quit, replaced), and the link exits on that.
const LINK_RESTART_DELAY_MS = 2000
const LINK_RESTART_MAX_MS = 60_000
/** Oubli's API: the server's origin in a built app, the address the renderer was built with. */
const REN_SERVER = normalizeApiBaseUrl(import.meta.env.VITE_API_BASE_URL)
let renServerToken: string | null = null
let desktopLink: ChildProcess | null = null
let linkRestartTimer: NodeJS.Timeout | null = null
let linkRestartDelay = LINK_RESTART_DELAY_MS
let linkRepo: string | null = null
let appQuitting = false
let oauthServer: Server | null = null
let oauthTimeout: NodeJS.Timeout | null = null
const clearOauthTimeout = () => {
  if (oauthTimeout) {
    clearTimeout(oauthTimeout)
    oauthTimeout = null
  }
}

async function builtFrom(): Promise<string | null> {
  const meta: unknown = JSON.parse(await readFile(join(app.getAppPath(), 'package.json'), 'utf8'))
  return typeof meta === 'object' && meta !== null && 'renRepo' in meta && typeof meta.renRepo === 'string'
    ? meta.renRepo : null
}

/** The hub's token from the checkout's `.env`: Oubli's pass on the server. */
async function renToken(repo: string): Promise<string | null> {
  const raw = await readFile(join(repo, '.env'), 'utf8').catch(() => null)
  const match = raw ? /^REN_HUB_TOKEN=(.*)$/m.exec(raw) : null
  const token = match?.[1]?.trim().replace(/^(['"])(.*)\1$/, '$2')
  return token ? token : null
}

/** Oubli's pass for the server's Oubli, as the phone app gives its pages: the browser itself sends it on the pages'
 *  calls (`credentials: 'include'`), WebSockets and frames (https://www.electronjs.org/docs/latest/api/cookies). */
async function setServerPass(): Promise<void> {
  if (!renServerToken) return
  await session.defaultSession.cookies.set({
    url: REN_SERVER, name: 'ren_token', value: renServerToken, secure: true, httpOnly: true, sameSite: 'no_restriction',
  })
}

/** Without the pass every call to the server is refused, so when the cookie is removed while Oubli.app runs, it is set
 *  again and the cause Electron gives (`changed`: explicit, expired, evicted) goes to `server-pass.log`. */
function keepServerPass(): void {
  const host = new URL(REN_SERVER).hostname
  session.defaultSession.cookies.on('changed', (_event, cookie, cause, removed) => {
    if (!removed || cookie.name !== 'ren_token' || cookie.domain?.replace(/^\./, '') !== host) return
    // An overwrite also reports its old cookie as removed, so only a cookie that is really gone is set again.
    void session.defaultSession.cookies.get({ url: REN_SERVER, name: 'ren_token' }).then(async (left) => {
      if (left.length > 0) return
      const logsDir = app.getPath('logs')
      await mkdir(logsDir, { recursive: true })
      await appendFile(join(logsDir, 'server-pass.log'), `${new Date().toISOString()} removed (${cause}), set again\n`)
      await setServerPass()
    })
  })
}

function scheduleDesktopLinkRestart(repo: string): void {
  if (appQuitting || powerPaused || linkRestartTimer) return
  const delay = linkRestartDelay
  linkRestartDelay = Math.min(linkRestartDelay * 2, LINK_RESTART_MAX_MS)
  linkRestartTimer = setTimeout(() => {
    linkRestartTimer = null
    void startDesktopLink(repo)
  }, delay)
}

async function startDesktopLink(repo: string): Promise<void> {
  linkRepo = repo
  if (appQuitting || desktopLink) return
  if (powerPaused || !net.isOnline()) {
    scheduleDesktopLinkRestart(repo)
    return
  }
  const startedAt = Date.now()
  const logsDir = app.getPath('logs')
  await mkdir(logsDir, { recursive: true })
  const log = await open(join(logsDir, 'desktop-link.log'), 'a')
  const child = spawn(join(repo, 'venv', 'bin', 'python'), ['-m', 'agent.desktop_link'], {
    cwd: repo,
    env: process.env,
    stdio: ['pipe', log.fd, log.fd],
  })
  await log.close()
  desktopLink = child
  child.once('exit', () => {
    if (desktopLink === child) desktopLink = null
    if (Date.now() - startedAt > 30_000) linkRestartDelay = LINK_RESTART_DELAY_MS
    scheduleDesktopLinkRestart(repo)
  })
}

app.on('will-quit', () => {
  appQuitting = true
  globalShortcut.unregisterAll()
  if (linkRestartTimer) {
    clearTimeout(linkRestartTimer)
    linkRestartTimer = null
  }
  desktopLink?.kill()
  clearOauthTimeout()
  oauthServer?.close()
  oauthServer = null
  rendererServerChild?.kill()
  rendererServerChild = null
  agentWorker?.kill()
  agentWorker = null
  agentTray?.destroy()
  agentTray = null
  const handle = mcpAppSandbox
  mcpAppSandbox = null
  mcpAppSandboxPromise = null
  if (handle) void handle.close()
  flushSessions()
})

// Oubli as the system's web browser. A link another app opens arrives as `open-url` (macOS, for the schemes Oubli.app's
// Info.plist declares), `open-file` (an HTML file) or a second instance's arguments (Windows, Linux), and opens in a
// new tab. Electron's docs: listen for `open-url` and `open-file` before `ready`, or the link that launched Oubli is lost.
const WEB_SCHEMES = ['http', 'https'] as const
const pendingLinks: Array<{ url: string; allowLocalHtml?: boolean }> = []

function linksIn(argv: string[]): Array<{ url: string; allowLocalHtml?: boolean }> {
  return argv.flatMap((arg) => /^https?:\/\//i.test(arg) ? [{ url: arg }]
    : /\.x?html?$/i.test(arg) && existsSync(arg) ? [{ url: pathToFileURL(arg).href, allowLocalHtml: true }] : [])
}

function flushLinks(): void {
  if (!mainWindow || mainWindow.isDestroyed() || pendingLinks.length === 0) return
  for (const item of pendingLinks.splice(0)) {
    tabsManager.switch(tabsManager.create(undefined, item.url, Boolean(item.allowLocalHtml)).id)
  }
  if (mainWindow.isMinimized()) mainWindow.restore()
  mainWindow.focus()
}

function openLink(url: string, allowLocalHtml = false): void {
  pendingLinks.push({ url, allowLocalHtml })
  if (!app.isReady()) return
  if (mainWindow && !mainWindow.isDestroyed() && !openingMainWindow) flushLinks()
  else void openMainWindow().then(flushLinks)
}

app.on('second-instance', (_event, argv) => { for (const item of linksIn(argv)) openLink(item.url, Boolean(item.allowLocalHtml)) })
app.on('open-url', (event, url) => {
  event.preventDefault()
  openLink(url)
})
app.on('open-file', (event, path) => {
  event.preventDefault()
  openLink(pathToFileURL(path).href, true)
})
pendingLinks.push(...linksIn(process.argv.slice(1)))

ipcMain.handle('default-browser:get', (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return WEB_SCHEMES.every((scheme) => app.isDefaultProtocolClient(scheme))
})

ipcMain.handle('default-browser:set', (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return WEB_SCHEMES.map((scheme) => app.setAsDefaultProtocolClient(scheme)).every(Boolean)
})

/** Oubli's app icon: dev and `npm run start` run the stock Electron bundle, whose icon is Electron's. */
function renAppIconFile(): string | undefined {
  return [join(app.getAppPath(), 'public', 'oubli-app-icon.png'), join(__dirname, '../renderer/oubli-app-icon.png')]
    .find((candidate) => existsSync(candidate))
}

/** The Oubli mark in the macOS Dock. */
async function setDockIcon(): Promise<void> {
  if (process.platform !== 'darwin' || !app.dock) return
  const file = renAppIconFile()
  if (file) app.dock.setIcon(nativeImage.createFromBuffer(await readFile(file)))
}

let mcpAppSandbox: McpAppSandboxServerHandle | null = null
let mcpAppSandboxPromise: Promise<McpAppSandboxServerHandle> | null = null

function ensureMcpAppSandbox(): Promise<McpAppSandboxServerHandle> {
  if (!mcpAppSandboxPromise) {
    let allowedHostOrigin = 'http://localhost:5173'
    if (process.env['ELECTRON_RENDERER_URL']) {
      try { allowedHostOrigin = originOf(new URL(process.env['ELECTRON_RENDERER_URL'])) } catch {}
    }
    mcpAppSandboxPromise = startMcpAppSandboxServer({ allowedHostOrigin }).then((handle) => {
      mcpAppSandbox = handle
      return handle
    })
  }
  return mcpAppSandboxPromise
}

app.whenReady().then(async () => {
  if (!singleInstance) return
  try {
    session.fromPartition(SESSION_PARTITION).setCodeCachePath(join(app.getPath('userData'), 'Partitions', 'default', 'code-cache'))
  } catch {}
  try {
    session.defaultSession.setCodeCachePath(join(app.getPath('userData'), 'shell-code-cache'))
  } catch {}
  if (app.isPackaged) {
    if (process.env['RON_RENDERER_PROTOCOL'] === 'http') {
      process.env['ELECTRON_RENDERER_URL'] = await serveRenderer()
    } else {
      registerAppProtocol()
      await migrateLegacyLocalStorage()
      process.env['ELECTRON_RENDERER_URL'] = APP_ORIGIN
    }
    const repo = await builtFrom()
    if (repo) {
      renServerToken = await renToken(repo)
      const cookieTask = setServerPass()
      keepServerPass()
      void startDesktopLink(repo)
      await cookieTask
    }
  }
  if (REN_SERVER.startsWith('https://')) {
    session.defaultSession.preconnect({ url: REN_SERVER, numSockets: 2 })
  }
  onBattery = powerMonitor.isOnBatteryPower()
  powerMonitor.on('suspend', () => {
    powerPaused = true
    syncPowerPolicy()
    flushSessions()
    if (linkRestartTimer) { clearTimeout(linkRestartTimer); linkRestartTimer = null }
  })
  powerMonitor.on('resume', () => {
    powerPaused = false
    syncPowerPolicy()
    if (linkRepo && !desktopLink) { linkRestartDelay = LINK_RESTART_DELAY_MS; void startDesktopLink(linkRepo) }
  })
  powerMonitor.on('lock-screen', () => { powerPaused = true; syncPowerPolicy() })
  powerMonitor.on('unlock-screen', () => { powerPaused = false; syncPowerPolicy() })
  powerMonitor.on('on-battery', () => { onBattery = true; syncPowerPolicy() })
  powerMonitor.on('on-ac', () => { onBattery = false; syncPowerPolicy() })
  if (process.platform === 'darwin') {
    thermalThrottled = isSevereThermal(powerMonitor.getCurrentThermalState())
    powerMonitor.on('thermal-state-change', ({ state }) => {
      const next = isSevereThermal(state)
      if (next !== thermalThrottled) { thermalThrottled = next; syncPowerPolicy() }
    })
  }
  powerMonitor.on('speed-limit-change', ({ limit }) => {
    const next = limit < 75 ? true : limit >= 85 ? false : thermalThrottled
    if (next !== thermalThrottled) { thermalThrottled = next; syncPowerPolicy() }
  })
  syncPowerPolicy()
  await openMainWindow()
  void setDockIcon().catch(() => undefined)
  initAgentTray()
  flushLinks()
  if (!globalShortcut.register(QUICK_AGENT_SHORTCUT, toggleQuickAgent)) {
    console.error(`Shortcut ${QUICK_AGENT_SHORTCUT} is taken by another app`)
  }
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit()
})

app.on('activate', () => {
  if (!mainWindow || mainWindow.isDestroyed()) void openMainWindow()
})

ipcMain.handle('mcp-apps:sandbox-origin', async (event) => {
  if (!validateIpcSender(event.senderFrame)) throw new Error('Untrusted sender')
  const handle = await ensureMcpAppSandbox()
  return handle.origin
})

const SECRETS_FILE = () => join(app.getPath('userData'), 'secrets.enc.json')
const ALLOWED_SECRET_KEY = /^sb-[a-z0-9-]+-auth-token$/
const isSafeStorageStrong = () =>
  safeStorage.isEncryptionAvailable() &&
  !(process.platform === 'linux' && safeStorage.getSelectedStorageBackend() === 'basic_text')
const readSecrets = (): Record<string, string> => {
  try { return JSON.parse(readFileSync(SECRETS_FILE(), 'utf8')) as Record<string, string> } catch { return {} }
}
const writeSecrets = (data: Record<string, string>) =>
  writeFileSync(SECRETS_FILE(), JSON.stringify(data), { mode: 0o600 })

ipcMain.handle('secrets:get', (event, key: unknown) => {
  if (!validateIpcSender(event.senderFrame) || typeof key !== 'string' || !ALLOWED_SECRET_KEY.test(key)) return null
  if (!isSafeStorageStrong()) return null
  const encoded = readSecrets()[key]
  if (!encoded) return null
  try { return safeStorage.decryptString(Buffer.from(encoded, 'base64')) } catch { return null }
})

ipcMain.handle('secrets:set', (event, key: unknown, value: unknown) => {
  if (!validateIpcSender(event.senderFrame) || typeof key !== 'string' || !ALLOWED_SECRET_KEY.test(key) || typeof value !== 'string') return false
  if (!isSafeStorageStrong()) return false
  try {
    writeSecrets({ ...readSecrets(), [key]: safeStorage.encryptString(value).toString('base64') })
    return true
  } catch {
    return false
  }
})

ipcMain.handle('secrets:remove', (event, key: unknown) => {
  if (!validateIpcSender(event.senderFrame) || typeof key !== 'string' || !ALLOWED_SECRET_KEY.test(key)) return false
  const next = readSecrets()
  delete next[key]
  try { writeSecrets(next) } catch {}
  return true
})

// Supabase OAuth (PKCE): the provider page loads in a Ron tab. Supabase then redirects to this
// one-shot loopback listener (RFC 8252 §7.3).
ipcMain.handle('auth:oauth-redirect', async (event) => {
  if (!validateIpcSender(event.senderFrame)) throw new Error('Untrusted sender')
  clearOauthTimeout()
  oauthServer?.close()
  const server = createServer((request, response) => {
    const port = (server.address() as { port: number } | null)?.port
    if (request.headers.host !== `127.0.0.1:${port}`) {
      response.writeHead(403).end()
      return
    }
    let callback: URL
    try {
      callback = new URL(request.url ?? '/', `http://127.0.0.1:${port}`)
    } catch {
      response.writeHead(400).end()
      return
    }
    if (callback.pathname !== '/auth/callback') {
      response.writeHead(404).end()
      return
    }
    response.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'no-referrer',
    })
      .end('<!doctype html><meta charset="utf-8"><title>Oubli</title><p style="font:16px system-ui;margin:3rem">Sign-in finished. Returning to Oubli.</p>')
    clearOauthTimeout()
    server.close()
    if (oauthServer === server) oauthServer = null
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('deep-link', callback.toString())
      mainWindow.show()
      mainWindow.focus()
    }
  })
  await new Promise<void>((resolve, reject) => {
    server.once('error', reject)
    server.listen(0, '127.0.0.1', resolve)
  })
  oauthServer = server
  oauthTimeout = setTimeout(() => {
    if (oauthServer === server) {
      server.close()
      oauthServer = null
    }
    oauthTimeout = null
  }, 180_000).unref()
  const address = server.address()
  if (!address || typeof address === 'string') throw new Error('OAuth listener has no port')
  return `http://127.0.0.1:${address.port}/auth/callback`
})

// IPC window controls
ipcMain.on('window-minimize', (event) => {
  if (!validateIpcSender(event.senderFrame)) return
  mainWindow?.minimize()
})

ipcMain.on('window-maximize', (event) => {
  if (!validateIpcSender(event.senderFrame)) return
  if (mainWindow?.isMaximized()) mainWindow?.unmaximize()
  else mainWindow?.maximize()
})

ipcMain.on('window-close', (event) => {
  if (!validateIpcSender(event.senderFrame)) return
  mainWindow?.close()
})

// Theme controls
ipcMain.handle('get-theme', (event) => {
  if (!validateIpcSender(event.senderFrame)) return 'light'
  return currentTheme
})

function syncWindowMaterial(): void {
  if (!mainWindow || mainWindow.isDestroyed()) return
  const dark = currentTheme === 'dark' || (currentTheme === 'system' && nativeTheme.shouldUseDarkColors)
  const clearSplitShell = isShellMounted && tabsManager.split.mode !== 'single'
  const key = `${currentTheme}:${dark}:${clearSplitShell}`
  if (key === lastMaterialKey) return
  lastMaterialKey = key
  if (process.platform === 'darwin') {
    nativeTheme.themeSource = currentTheme === 'system' ? 'system' : dark ? 'dark' : 'light'
  }
  void applyWindowMaterial(mainWindow, currentTheme, dark, clearSplitShell).catch((error) => {
    console.warn('[glass] could not apply window material:', error)
  })
}

ipcMain.handle('set-theme', (event, theme: 'light' | 'dark' | 'glass' | 'system') => {
  if (!validateIpcSender(event.senderFrame)) return currentTheme
  currentTheme = theme
  if (!mainWindow) return theme

  syncWindowMaterial()
  return theme
})

// Navigation controls
ipcMain.handle('browser:navigate', (event, url: string) => {
  if (!validateIpcSender(event.senderFrame)) return
  return tabsManager.navigateActive(url)
})

// The ElevenLabs agents' browser_* client tools, answered on this window's tabs.
const agentBrowserTabs: AgentBrowserTabs = {
  list: () => {
    const targetId = tabsManager.agentTarget?.id
    return tabsManager.list().map((tab) => ({ id: tab.id, url: tab.url, title: tab.title, owner: tab.owner, isActive: tab.id === targetId }))
  },
  open: (url) => tabsManager.createAgentTab(url).id,
  select: (id) => tabsManager.setAgentTarget(id),
  close: (id) => tabsManager.close(id),
  navigate: (id, url) => {
    tabsManager.setAgentTarget(id)
    return tabsManager.agentNavigate(url).id
  },
  back: () => tabsManager.agentHistory('back'),
  forward: () => tabsManager.agentHistory('forward'),
  reload: () => tabsManager.agentHistory('reload'),
  view: (id) => tabsManager.view(id),
  // A real mouse click only on the person's own tab on screen; Oubli's tabs are clicked in the page.
  displayed: (id) => tabsManager.isTabDisplayed(id) && tabsManager.get(id)?.owner === 'user',
}

ipcMain.handle('agent-browser:run', (event, name: string, parameters: unknown) => {
  if (!validateIpcSender(event.senderFrame)) throw new Error('Not allowed.')
  if (userTakeoverActive) {
    throw new Error('Browser takeover is active: wait until the user hands control back.')
  }
  return runAgentBrowserTool(agentBrowserTabs, name, parameters)
})

// While a voice conversation is on, the computer stays awake and the screen may still turn off: Electron's
// powerSaveBlocker 'prevent-app-suspension' ("Keeps system active but allows screen to be turned off").
const voiceConversations = new Map<number, () => void>()
let voiceBlocker: number | null = null
function syncVoiceBlocker(): void {
  if (voiceConversations.size > 0 && voiceBlocker === null) {
    voiceBlocker = powerSaveBlocker.start('prevent-app-suspension')
  } else if (voiceConversations.size === 0 && voiceBlocker !== null) {
    if (powerSaveBlocker.isStarted(voiceBlocker)) powerSaveBlocker.stop(voiceBlocker)
    voiceBlocker = null
  }
}
function releaseVoiceAwake(senderId: number): void {
  const detach = voiceConversations.get(senderId)
  if (!detach) return
  voiceConversations.delete(senderId)
  detach()
  syncVoiceBlocker()
}
ipcMain.on('voice:awake', (event, on: boolean) => {
  if (!validateIpcSender(event.senderFrame)) return
  const sender = event.sender
  const senderId = sender.id
  if (on) {
    if (!voiceConversations.has(senderId) && !sender.isDestroyed()) {
      const onRelease = () => releaseVoiceAwake(senderId)
      sender.once('destroyed', onRelease)
      sender.once('render-process-gone', onRelease)
      sender.once('did-navigate', onRelease)
      voiceConversations.set(senderId, () => {
        if (!sender.isDestroyed()) {
          sender.removeListener('destroyed', onRelease)
          sender.removeListener('render-process-gone', onRelease)
          sender.removeListener('did-navigate', onRelease)
        }
      })
    }
  } else {
    releaseVoiceAwake(senderId)
  }
  syncVoiceBlocker()
})
app.on('before-quit', () => {
  for (const senderId of [...voiceConversations.keys()]) releaseVoiceAwake(senderId)
  if (voiceBlocker !== null) {
    if (powerSaveBlocker.isStarted(voiceBlocker)) powerSaveBlocker.stop(voiceBlocker)
    voiceBlocker = null
  }
})

ipcMain.handle('browser:search', (event, query: string, level?: string) => {
  if (!validateIpcSender(event.senderFrame)) return
  const trimmed = (query || '').trim()
  if (!trimmed) return { success: false }
  const suffix = level ? `&level=${encodeURIComponent(level)}` : ''
  return tabsManager.navigateActive(`ron://search?q=${encodeURIComponent(trimmed)}${suffix}`)
})

ipcMain.handle('browser:go-back', (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return tabsManager.goBackActive()
})

ipcMain.handle('browser:go-forward', (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return tabsManager.goForwardActive()
})

ipcMain.handle('browser:can-go-back', (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return tabsManager.canGoBackActive()
})

ipcMain.handle('browser:can-go-forward', (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return tabsManager.canGoForwardActive()
})

ipcMain.handle('browser:reload', (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return tabsManager.reloadActive()
})

ipcMain.handle('browser:get-url', (event) => {
  if (!validateIpcSender(event.senderFrame)) return ''
  return tabsManager.activeTab?.url ?? ''
})

ipcMain.on('browser:preconnect', (event, rawUrl: unknown) => {
  if (!validateIpcSender(event.senderFrame) || typeof rawUrl !== 'string') return
  try {
    const { origin, protocol } = new URL(rawUrl)
    if (protocol === 'https:') session.fromPartition(SESSION_PARTITION).preconnect({ url: origin, numSockets: 1 })
  } catch {}
})

ipcMain.on('browser:set-panel-open', (event, isOpen: boolean) => {
  if (!validateIpcSender(event.senderFrame)) return
  const next = Boolean(isOpen)
  if (next === isAgentPanelOpen) return
  isAgentPanelOpen = next
  updateWebContentsViewBounds()
})

ipcMain.on('browser:set-side-inset', (event, width: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  const next = Number.isFinite(width) && width > 0 ? width : 0
  const nextOpen = next > 0
  if (hasExplicitSideInset && next === rightSideInset && nextOpen === isAgentPanelOpen) return
  hasExplicitSideInset = true
  rightSideInset = next
  isAgentPanelOpen = nextOpen
  updateWebContentsViewBounds()
})

ipcMain.handle('browser:set-shell-mounted', (event, mounted: boolean) => {
  if (!validateIpcSender(event.senderFrame)) return { success: false }
  const next = Boolean(mounted)
  if (isShellMounted === next) return { success: true }
  isShellMounted = next
  if (!next) splitDropSurface.preview(null)
  repairSurface.setShellMounted(next)
  contextSurface.onShellMountedChanged(next)
  tabsManager.updateActiveViewBounds()
  tabsManager.emitTabsUpdated()
  return { success: true }
})

const cursorCssKeys = new WeakMap<Electron.WebContents, string>()
const cursorCssSeq = new WeakMap<Electron.WebContents, number>()
const cursorNavBound = new WeakSet<Electron.WebContents>()
const CURSOR_SVG_DATA_URI = `data:image/svg+xml;utf8,${encodeURIComponent(CURSOR_SVG)}`

async function clearAgentCursor(wc?: Electron.WebContents): Promise<void> {
  if (!wc || wc.isDestroyed()) return
  cursorCssSeq.set(wc, (cursorCssSeq.get(wc) ?? 0) + 1)
  const key = cursorCssKeys.get(wc)
  if (!key) return
  cursorCssKeys.delete(wc)
  await wc.removeInsertedCSS(key).catch(() => undefined)
}

ipcMain.on('browser:set-agent-cursor', (event, point: { x?: number; y?: number } | null) => {
  if (!validateIpcSender(event.senderFrame)) return
  const wc = tabsManager.agentTarget?.view?.webContents
  if (!wc || wc.isDestroyed()) return
  const x = !userTakeoverActive && typeof point?.x === 'number' && Number.isFinite(point.x) ? point.x - CURSOR_TIP : null
  const y = !userTakeoverActive && typeof point?.y === 'number' && Number.isFinite(point.y) ? point.y - CURSOR_TIP : null
  if (x === null || y === null) {
    void clearAgentCursor(wc)
    return
  }
  if (!cursorNavBound.has(wc)) {
    cursorNavBound.add(wc)
    wc.on('did-navigate', () => {
      cursorCssKeys.delete(wc)
      cursorCssSeq.set(wc, (cursorCssSeq.get(wc) ?? 0) + 1)
    })
  }
  const seq = (cursorCssSeq.get(wc) ?? 0) + 1
  cursorCssSeq.set(wc, seq)
  const css = `html::after{content:"";position:fixed;left:${x}px;top:${y}px;width:28px;height:28px;z-index:2147483647;pointer-events:none;background:url("${CURSOR_SVG_DATA_URI}") no-repeat center/contain;opacity:.92;}`
  const prevKey = cursorCssKeys.get(wc)
  void wc.insertCSS(css, { cssOrigin: 'user' }).then((nextKey) => {
    if (wc.isDestroyed() || cursorCssSeq.get(wc) !== seq) {
      void wc.removeInsertedCSS(nextKey).catch(() => undefined)
      return
    }
    cursorCssKeys.set(wc, nextKey)
    if (prevKey) void wc.removeInsertedCSS(prevKey).catch(() => undefined)
  }).catch(() => undefined)
})

function syncAgentTray(): void {
  if (!agentTray) return
  agentTray.setToolTip(userTakeoverActive ? 'Oubli — Automation Paused' : 'Oubli')
  agentTray.setContextMenu(Menu.buildFromTemplate([
    {
      label: 'Show Oubli',
      click: () => {
        if (mainWindow && !mainWindow.isDestroyed()) {
          if (mainWindow.isMinimized()) mainWindow.restore()
          mainWindow.show()
          mainWindow.focus()
        } else {
          void openMainWindow()
        }
      },
    },
    {
      label: 'Pause Automation',
      type: 'checkbox',
      checked: userTakeoverActive,
      click: (item) => { applyUserTakeover(item.checked) },
    },
    { type: 'separator' },
    { label: 'Quit Oubli', click: () => app.quit() },
  ]))
}

function initAgentTray(): void {
  if (agentTray) return
  const file = renAppIconFile()
  const rawIcon = file ? nativeImage.createFromPath(file) : nativeImage.createEmpty()
  const icon = rawIcon.isEmpty() ? rawIcon : rawIcon.resize({ width: 16, height: 16 })
  agentTray = new Tray(icon)
  syncAgentTray()
}

function applyUserTakeover(active: boolean) {
  userTakeoverActive = Boolean(active)
  setUserTakeover(userTakeoverActive)
  const activeTab = tabsManager.activeTab
  if (userTakeoverActive) {
    takeoverBreadcrumbs = []
    if (activeTab?.url) {
      recordTakeoverBreadcrumb(activeTab.url, activeTab.title)
    }
    void clearAgentCursor(activeTab?.view?.webContents)
    tabsManager.focusActiveSurface()
  }
  syncAgentTray()
  const payload = {
    active: userTakeoverActive,
    url: activeTab?.url ?? '',
    title: activeTab?.title ?? '',
    breadcrumbs: [...takeoverBreadcrumbs],
  }
  mainWindow?.webContents.send('browser:takeover-changed', payload)
  return payload
}

ipcMain.handle('browser:set-takeover', (event, active: boolean) => {
  if (!validateIpcSender(event.senderFrame)) return { success: false, active: userTakeoverActive }
  return { success: true, ...applyUserTakeover(active) }
})

ipcMain.handle('browser:get-takeover', (event) => {
  if (!validateIpcSender(event.senderFrame)) return { active: false, url: '', title: '', breadcrumbs: [] }
  const activeTab = tabsManager.activeTab
  return {
    active: userTakeoverActive,
    url: activeTab?.url ?? '',
    title: activeTab?.title ?? '',
    breadcrumbs: [...takeoverBreadcrumbs],
  }
})

ipcMain.on('browser:set-drawer-height', (event, height: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  const next = Number.isFinite(height) && height >= 0 ? height : COLLAPSED_DRAWER_HEIGHT
  if (next === drawerHeight) return
  drawerHeight = next
  updateWebContentsViewBounds()
})

// Measured header (toolbar + tab strip) height in CSS px. Also sent on every
// renderer resize, which is how shell zoom changes reach the view bounds.
ipcMain.on('browser:set-chrome-height', (event, height: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  const next = Number.isFinite(height) && height > 0 ? height : CHROME_HEIGHT
  if (next === chromeHeight) return
  chromeHeight = next
  updateWebContentsViewBounds()
})

// Measured width of the persistent left sidebar in CSS px (0 = closed).
ipcMain.on('browser:set-sidebar-width', (event, width: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  const next = Number.isFinite(width) && width > 0 ? width : 0
  if (next === sidebarWidth) return
  sidebarWidth = next
  updateWebContentsViewBounds()
})

ipcMain.on('interests:set-menu', (event, payload: InterestMenuPayload) => {
  if (!validateIpcSender(event.senderFrame)) return
  if (!payload || !Array.isArray(payload.interests)) return
  interestMenu = {
    interests: payload.interests,
    stories: Array.isArray(payload.stories) ? payload.stories : [],
    agents: Array.isArray(payload.agents) ? payload.agents : [],
  }
})

ipcMain.on('interests:set-inset', (event, _width: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  // Full-shell rendering: websites never reserve a blank column for the Context Widget.
})

ipcMain.on('context-surface:update', (event, state: ContextSurfaceSnapshot) => {
  if (!validateIpcSender(event.senderFrame)) return
  if (!state || typeof state !== 'object' || !('layout' in state)) return
  contextSurface.update(state)
})

// Only the shell's main frame may drive the repair surface (never a page or an iframe).
ipcMain.on('repair-surface:update', (event, state: RepairSurfaceState) => {
  if (!validateIpcSender(event.senderFrame)) return
  if (!state || typeof state !== 'object' || !('repair' in state)) return
  repairSurface.update(state)
})

// Tabs IPC
ipcMain.handle('create-tab', (event, url?: string, clientTabId?: string) => {
  if (!validateIpcSender(event.senderFrame)) return { success: false }
  // The record owns a WebContentsView. Returning it makes Electron try to clone that view's Session.
  const created = tabsManager.create(clientTabId, url)
  return { success: true, id: created.id, url: created.url, title: created.title, isExternal: created.isExternal }
})

ipcMain.handle('close-tab', (event, tabId: string) => {
  if (!validateIpcSender(event.senderFrame)) return
  return tabsManager.close(tabId)
})

ipcMain.handle('switch-tab', (event, tabId: string) => {
  if (!validateIpcSender(event.senderFrame)) return
  return tabsManager.switch(tabId)
})

ipcMain.handle('tabs:watch-agent', (event, tabId: string | null) => {
  if (!validateIpcSender(event.senderFrame)) return false
  return tabsManager.watch(typeof tabId === 'string' ? tabId : null)
})

ipcMain.handle('tabs:list', (event) => {
  if (!validateIpcSender(event.senderFrame)) return []
  return tabsManager.list()
})

ipcMain.handle('tabs:get-split', (event) => {
  if (!validateIpcSender(event.senderFrame)) return SINGLE_SPLIT_STATE
  return tabsManager.split
})

ipcMain.handle('tabs:split', (event, tabId: string, zone: SplitDropZone, source?: 'strip' | 'pane') => {
  if (!validateIpcSender(event.senderFrame)) return { success: false, split: SINGLE_SPLIT_STATE }
  splitDropSurface.preview(null)
  return tabsManager.splitTab(tabId, zone, source ?? 'strip')
})

ipcMain.handle('tabs:unsplit', (event, tabId?: string, all?: boolean) => {
  if (!validateIpcSender(event.senderFrame)) return { success: false, split: SINGLE_SPLIT_STATE }
  splitDropSurface.preview(null)
  return tabsManager.unsplitTab(tabId, Boolean(all))
})

ipcMain.handle('tabs:navigate', (event, tabId: string, url: string) => {
  if (!validateIpcSender(event.senderFrame)) return { success: false }
  return tabsManager.navigateTab(tabId, url, false)
})

ipcMain.on('tabs:preview-split-drop', (event, zone: SplitDropZone | null) => {
  if (!validateIpcSender(event.senderFrame)) return
  const validZones = new Set<string>(['regroup', 'left', 'right', 'topLeft', 'bottomLeft', 'topRight', 'bottomRight'])
  splitDropSurface.preview(typeof zone === 'string' && validZones.has(zone) ? zone : null)
})

ipcMain.handle('tabs:get-context', async (event, tabId: string) => {
  if (!validateIpcSender(event.senderFrame)) return { success: false, error: 'Unauthorized' }
  const tab = tabsManager.get(tabId)
  if (!tab) return { success: false, error: 'Unknown tab' }

  const record = tabsManager.materializeView(tabId)
  const webContents = record?.webContents
  if (!webContents || webContents.isDestroyed()) {
    return {
      success: true,
      context: {
        id: tab.id,
        url: tab.url,
        title: tab.title,
        favicon: tab.favicon,
        isExternal: !tab.url.startsWith('ron://') && tab.url !== 'about:blank',
      },
    }
  }

  let pageText = ''
  let pageHtml = ''
  let metas: Array<{ name: string; content: string }> = []
  try {
    const snap = await runInIsolatedWorld(webContents, `(() => {
      const safe = (fn, d) => { try { return fn() } catch { return d } };
      return {
        text: safe(() => document.body?.innerText ?? '', ''),
        html: safe(() => document.documentElement?.outerHTML ?? '', ''),
        metas: safe(() => Array.from(document.querySelectorAll('meta[name], meta[property]')).map((n) => ({
          name: n.getAttribute('name') || n.getAttribute('property') || '',
          content: n.getAttribute('content') || '',
        })).filter((e) => e.name && e.content), []),
      };
    })()`) as { text?: unknown; html?: unknown; metas?: Array<{ name: string; content: string }> } | null
    pageText = typeof snap?.text === 'string' ? snap.text : ''
    pageHtml = typeof snap?.html === 'string' ? snap.html : ''
    metas = Array.isArray(snap?.metas) ? snap.metas : []
  } catch { /* Detached or restricted document. */ }

  return {
    success: true,
    context: {
      id: tab.id,
      url: tab.url,
      title: tab.title,
      favicon: tab.favicon,
      isExternal: !tab.url.startsWith('ron://') && tab.url !== 'about:blank',
      dom: { html: pageHtml, text: pageText, metas, localStorage: {}, sessionStorage: {} },
    },
  }
})

async function readAllFramesText(wc: Electron.WebContents, maxPerFrame = 4000, maxFrames = 8) {
  const mainSnap = await runInIsolatedWorld(wc, `({
    selectedText: window.getSelection()?.toString() ?? '',
    pageText: document.body?.innerText ?? '',
    pageHtml: document.documentElement?.outerHTML ?? '',
  })`).catch(() => ({ selectedText: '', pageText: '', pageHtml: '' })) as {
    selectedText?: unknown
    pageText?: unknown
    pageHtml?: unknown
  } | null
  const subframes: Array<{ origin: string; url: string; text: string }> = []
  for (const frame of wc.mainFrame.framesInSubtree.slice(1, maxFrames + 1)) {
    if (frame.detached || frame.isDestroyed() || !/^https?:/i.test(frame.url)) continue
    try {
      const text = await Promise.race([
        frame.executeJavaScript(`(document.body?.innerText ?? '').slice(0, ${maxPerFrame})`),
        new Promise<string>((_, reject) => setTimeout(() => reject(new Error('timeout')), 350)),
      ])
      if (typeof text === 'string' && text.trim()) {
        subframes.push({ origin: frame.origin, url: frame.url, text })
      }
    } catch { /* Detached, sandboxed, or slow cross-origin frame. */ }
  }
  return {
    selectedText: typeof mainSnap?.selectedText === 'string' ? mainSnap.selectedText : '',
    pageText: typeof mainSnap?.pageText === 'string' ? mainSnap.pageText : '',
    pageHtml: typeof mainSnap?.pageHtml === 'string' ? mainSnap.pageHtml : '',
    subframes,
  }
}

ipcMain.handle('browser:get-panel-context', async (event) => {
  if (!validateIpcSender(event.senderFrame)) return null

  let selectedText = ''
  let pageText = ''
  let pageHtml = ''
  let subframes: Array<{ origin: string; url: string; text: string }> = []

  const activeTab = tabsManager.activeTab
  if (activeTab?.view && !activeTab.view.webContents.isDestroyed()) {
    const webContents = activeTab.view.webContents
    try {
      const snap = await readAllFramesText(webContents)
      selectedText = snap.selectedText
      pageText = snap.pageText
      pageHtml = snap.pageHtml
      subframes = snap.subframes
    } catch {}
  }

  const [, windowHeight] = mainWindow ? mainWindow.getSize() : [800, 600]

  return {
    url: activeTab?.url ?? '',
    title: activeTab?.title ?? '',
    selected_text: selectedText,
    text: pageText,
    html: pageHtml,
    subframes,
    tabs: tabsManager.list(),
    theme: currentTheme,
    width: agentPanelWidth,
    height: windowHeight,
  }
})

ipcMain.handle('browser:get-html', async (event) => {
  if (!validateIpcSender(event.senderFrame)) return ''
  const activeTab = tabsManager.activeTab
  if (activeTab?.view && !activeTab.view.webContents.isDestroyed()) {
    try {
      return String(await runInIsolatedWorld(activeTab.view.webContents, 'document.documentElement?.outerHTML ?? ""') ?? '')
    } catch {}
  }
  return ''
})

ipcMain.handle('browser:get-text', async (event) => {
  if (!validateIpcSender(event.senderFrame)) return ''
  const activeTab = tabsManager.activeTab
  if (activeTab?.view && !activeTab.view.webContents.isDestroyed()) {
    try {
      return String(await runInIsolatedWorld(activeTab.view.webContents, 'document.body?.innerText ?? ""') ?? '')
    } catch {}
  }
  return ''
})

type ScreenshotOptions = { maxEdge?: number; quality?: number }

const jpegBytes = (image: NativeImage, options?: ScreenshotOptions): Uint8Array => {
  if (image.isEmpty()) return new Uint8Array(0)
  let target = image
  const rawMaxEdge = options?.maxEdge
  if (typeof rawMaxEdge === 'number' && Number.isFinite(rawMaxEdge) && rawMaxEdge > 0) {
    const maxEdge = Math.round(rawMaxEdge)
    const { width, height } = image.getSize()
    if (width > maxEdge || height > maxEdge) {
      target = width >= height
        ? image.resize({ width: maxEdge, quality: 'good' })
        : image.resize({ height: maxEdge, quality: 'good' })
    }
  }
  const rawQuality = options?.quality
  const quality = typeof rawQuality === 'number' && Number.isFinite(rawQuality)
    ? Math.max(1, Math.min(100, Math.round(rawQuality)))
    : 70
  return target.toJPEG(quality)
}

const jpegDataUrl = (image: NativeImage, options?: ScreenshotOptions): string => {
  const bytes = jpegBytes(image, options)
  return bytes.byteLength ? `data:image/jpeg;base64,${Buffer.from(bytes).toString('base64')}` : ''
}

const captureActiveScreenshot = async (): Promise<NativeImage | null> => {
  const activeTab = tabsManager.activeTab
  if (activeTab?.view && !activeTab.view.webContents.isDestroyed()) {
    try {
      const img = await activeTab.view.webContents.capturePage(undefined, { stayHidden: true })
      if (!img.isEmpty()) return img
    } catch {}
  }
  if (!mainWindow || mainWindow.isDestroyed()) return null
  try {
    const paneCell = tabsManager.activeInternalPaneBounds()
    if (paneCell && paneCell.width > 0 && paneCell.height > 0) {
      return await mainWindow.webContents.capturePage({
        x: paneCell.x,
        y: paneCell.y,
        width: Math.max(1, paneCell.width),
        height: Math.max(1, paneCell.height),
      })
    }
    const [width = 0, height = 0] = mainWindow.getContentSize()
    const zoom = getShellZoomFactor()
    const left = Math.min(Math.ceil(sidebarWidth * zoom), Math.max(0, width - 1))
    const effectiveRightCss = hasExplicitSideInset ? rightSideInset : (isAgentPanelOpen ? agentPanelWidth : 0)
    const panel = Math.min(Math.ceil(effectiveRightCss * zoom), Math.max(0, width - left - 1))
    return await mainWindow.webContents.capturePage({ x: left, y: 0, width: Math.max(1, width - left - panel), height: Math.max(1, height) })
  } catch {
    return null
  }
}

ipcMain.handle('browser:screenshot', async (event, options?: ScreenshotOptions) => {
  if (!validateIpcSender(event.senderFrame)) return ''
  const img = await captureActiveScreenshot()
  return img ? jpegDataUrl(img, options) : ''
})

ipcMain.handle('browser:screenshot-bytes', async (event, options?: ScreenshotOptions) => {
  if (!validateIpcSender(event.senderFrame)) return new Uint8Array(0)
  const img = await captureActiveScreenshot()
  return img ? jpegBytes(img, options) : new Uint8Array(0)
})

const frameStreams = new Map<number, {
  sender: Electron.WebContents
  wc: Electron.WebContents | null
  options?: (ScreenshotOptions & { minIntervalMs?: number }) | undefined
  stop: () => void
}>()

let workerSeq = 0
const workerPending = new Map<number, (res: { changed: boolean; hash: string; base64?: string }) => void>()

function ensureAgentWorker(): Electron.UtilityProcess {
  if (!agentWorker) {
    const worker = utilityProcess.fork(join(__dirname, 'agent-worker.js'), [], {
      serviceName: 'ren-agent-worker',
      stdio: 'ignore',
    })
    worker.on('message', (msg: { id: number; changed: boolean; hash: string; base64?: string }) => {
      const resolve = workerPending.get(msg.id)
      workerPending.delete(msg.id)
      resolve?.(msg)
    })
    worker.once('exit', () => {
      if (agentWorker === worker) agentWorker = null
      for (const [, resolve] of workerPending) resolve({ changed: true, hash: '' })
      workerPending.clear()
    })
    agentWorker = worker
  }
  return agentWorker
}

function dedupeFrame(key: string, jpeg: Uint8Array): Promise<{ changed: boolean; hash: string; base64?: string }> {
  const worker = ensureAgentWorker()
  const id = ++workerSeq
  return new Promise((resolve) => {
    workerPending.set(id, resolve)
    worker.postMessage({ kind: 'dedupe', id, key, jpeg })
  })
}

function resetFrameKey(key: string): void {
  agentWorker?.postMessage({ kind: 'reset', key })
}

const stopFrameStream = (senderId: number) => {
  const entry = frameStreams.get(senderId)
  if (!entry) return
  frameStreams.delete(senderId)
  resetFrameKey(`stream:${senderId}`)
  entry.stop()
}

function bindFrameStream(senderId: number): void {
  const entry = frameStreams.get(senderId)
  if (!entry) return
  entry.stop()
  const key = `stream:${senderId}`
  resetFrameKey(key)
  const { sender, options } = entry
  if (sender.isDestroyed()) {
    frameStreams.delete(senderId)
    return
  }
  const wc = tabsManager.activeTab?.view?.webContents ?? null
  if (!wc || wc.isDestroyed()) {
    entry.wc = null
    entry.stop = () => {}
    return
  }
  const minMs = Math.max(200, Math.min(5000, Math.round(options?.minIntervalMs ?? 1000)))
  let lastSent = 0
  let gen = 0
  const emit = (image: Electron.NativeImage) => {
    if (sender.isDestroyed()) { stopFrameStream(senderId); return }
    const bytes = jpegBytes(image, options)
    if (!bytes.byteLength) return
    const myGen = ++gen
    void dedupeFrame(key, bytes).then((res) => {
      if (myGen !== gen || sender.isDestroyed() || frameStreams.get(senderId)?.wc !== wc) return
      if (res.changed) {
        const b64 = res.base64 ?? Buffer.from(bytes).toString('base64')
        sender.send('browser:frame', `data:image/jpeg;base64,${b64}`)
      }
    })
  }
  const onFrame = (image: Electron.NativeImage, dirtyRect: Electron.Rectangle) => {
    if (dirtyRect.width === 0 || dirtyRect.height === 0) return
    const now = Date.now()
    if (now - lastSent < minMs) return
    lastSent = now
    emit(image)
  }
  void wc.capturePage(undefined, { stayHidden: true }).then((img) => {
    if (frameStreams.get(senderId)?.wc === wc) { lastSent = Date.now(); emit(img) }
  }).catch(() => undefined)
  wc.beginFrameSubscription(false, onFrame)
  const onSenderGone = () => stopFrameStream(senderId)
  const onWcGone = () => {
    if (frameStreams.get(senderId)?.wc === wc) {
      entry.wc = null
      entry.stop = () => {}
    }
  }
  sender.once('destroyed', onSenderGone)
  sender.once('render-process-gone', onSenderGone)
  wc.once('destroyed', onWcGone)
  entry.wc = wc
  entry.stop = () => {
    if (!wc.isDestroyed()) {
      wc.endFrameSubscription()
      wc.removeListener('destroyed', onWcGone)
    }
    if (!sender.isDestroyed()) {
      sender.removeListener('destroyed', onSenderGone)
      sender.removeListener('render-process-gone', onSenderGone)
    }
  }
}

function retargetFrameStreams(): void {
  for (const senderId of [...frameStreams.keys()]) bindFrameStream(senderId)
}

ipcMain.on('browser:frame-stream-start', (event, options?: ScreenshotOptions & { minIntervalMs?: number }) => {
  if (!validateIpcSender(event.senderFrame)) return
  const sender = event.sender
  stopFrameStream(sender.id)
  if (sender.isDestroyed()) return
  frameStreams.set(sender.id, { sender, wc: null, options, stop: () => {} })
  bindFrameStream(sender.id)
})

ipcMain.on('browser:frame-stream-stop', (event) => {
  if (validateIpcSender(event.senderFrame)) stopFrameStream(event.sender.id)
})

ipcMain.handle('browser:set-panel-mode', (event, mode: 'narrow' | 'wide' | 'fullscreen') => {
  if (!validateIpcSender(event.senderFrame)) return
  if (!mainWindow) return

  currentPanelMode = mode
  const [windowWidth = 0] = mainWindow.getSize()
  if (mode === 'narrow') {
    agentPanelWidth = 420
  } else if (mode === 'wide') {
    agentPanelWidth = Math.min(800, Math.floor(windowWidth * 0.5))
  } else if (mode === 'fullscreen') {
    agentPanelWidth = windowWidth
  }

  updateWebContentsViewBounds()
  mainWindow.webContents.send('browser:panel-mode-changed', { mode, width: agentPanelWidth })
})

ipcMain.handle('media:ensure-access', async (event, kind: 'microphone' | 'camera') => {
  if (!validateIpcSender(event.senderFrame) || (kind !== 'microphone' && kind !== 'camera')) {
    return { status: 'denied', granted: false }
  }
  return ensureMacMediaAccess(kind)
})

ipcMain.handle('media:open-settings', async (event, kind: unknown) => {
  if (!validateIpcSender(event.senderFrame) || (kind !== 'microphone' && kind !== 'camera')) return false
  if (process.platform === 'darwin') {
    const pane = kind === 'camera' ? 'Privacy_Camera' : 'Privacy_Microphone'
    return safeOpenExternal(`x-apple.systempreferences:com.apple.preference.security?${pane}`)
  }
  return false
})

ipcMain.handle('perf:snapshot', (event) => {
  if (!validateIpcSender(event.senderFrame)) return null
  const tabByPid = new Map<number, { id: string; url: string }>()
  for (const tab of tabsManager.list()) {
    const wc = tabsManager.view(tab.id)?.webContents
    if (wc && !wc.isDestroyed()) tabByPid.set(wc.getOSProcessId(), { id: tab.id, url: tab.url })
  }
  return app.getAppMetrics().map((m) => ({
    pid: m.pid,
    type: m.type,
    name: m.name ?? m.serviceName ?? '',
    cpuPercent: m.cpu.percentCPUUsage,
    workingSetKB: m.memory.workingSetSize,
    tab: tabByPid.get(m.pid) ?? null,
  }))
})

ipcMain.handle('perf:trace', async (event, action: 'start' | 'stop') => {
  if (!validateIpcSender(event.senderFrame) || process.env['RON_ENABLE_TRACING'] !== '1') return null
  if (action === 'start') {
    await contentTracing.startRecording({
      categoryFilter: 'blink.user_timing,devtools.timeline,loading,navigation,netlog,electron',
      traceOptions: 'record-until-full',
    })
    return 'recording'
  }
  return contentTracing.stopRecording()
})

ipcMain.handle('browser:cache-stats', async (event) => {
  if (!validateIpcSender(event.senderFrame)) return null
  return { httpCacheBytes: await session.fromPartition(SESSION_PARTITION).getCacheSize() }
})

ipcMain.handle('browser:clear-code-cache', async (event) => {
  if (!validateIpcSender(event.senderFrame)) return false
  await session.fromPartition(SESSION_PARTITION).clearCodeCaches({ urls: [] })
  return true
})
