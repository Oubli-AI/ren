# Electron 39.8.10 SDK Audit — Application Performance

- **Scope:** Startup latency, IPC throughput/serialization, main-process event-loop responsiveness, `BrowserWindow`/`WebContentsView` creation/show-path/resize/compositing, preload/shell render-path bottlenecks.
- **Target Runtime:** Electron `39.8.10` (Chromium `142.0.7444.265`, Node.js `22.22.1`, V8 `14.2.231.22-electron.0`).
- **Primary Sources Verified:**
  - `node_modules/electron/electron.d.ts` (Electron `39.8.10`, at `/Users/tims-stuff/.gemini/antigravity/worktrees/ren-v5/node_modules/electron/electron.d.ts`)
  - Official `electronjs.org` API docs referenced inline via each `electron.d.ts` `// Docs:` annotation
  - Ren checkout: `/Users/tims-stuff/.gemini/antigravity/worktrees/RonBrowserRebuild/ren-vps-native-fixes/` (read-only audit; no source files modified)

---

## Current Baseline (Already Implemented — Not Re-Recommended)

- **Modern view hierarchy:** Uses `WebContentsView` instead of deprecated `BrowserView` (`electron/main.ts:805`, `electron/context-surface.ts:379`, `electron/repair-surface.ts:159`, `electron/split-drop-surface.ts:392`).
- **Zero synchronous renderer IPC:** `ipcRenderer.sendSync` is absent across `electron/` and `src/`.
- **Hidden-until-ready show path:** `show: false` with `ready-to-show` on `mainWindow` when `!IS_CLOUD_BROWSER` (`electron/main.ts:1245,1454-1456`), `quickAgentWindow` (`electron/main.ts:1518,1543`), and `ScreenAccessSurface` (`electron/screen-access-surface.ts:118,135`).
- **Lazy view/window reuse:** Reuses `quickAgentWindow` (`electron/main.ts:1509-1514`), `RepairSurface` view (`electron/repair-surface.ts:211-220`), `SplitDropSurface` view (`electron/split-drop-surface.ts:439-453`), and `ScreenAccessSurface` window (`electron/screen-access-surface.ts:89-93`).
- **Non-blocking auxiliary startup:** `mcpPromise` and `ensureMcpAppSandbox()` start without awaiting before `createWindow()` (`electron/main.ts:1234,1866`).
- **Tab code-cache path:** `tabSession.setCodeCachePath(join(app.getPath('userData'), 'code-cache'))` is set for `persist:default` (`electron/main.ts:1401-1403`).
- **Detached tab throttling:** `TabsManager.syncVisibleViews` calls `setBackgroundThrottling(true)` when detaching hidden tab views (`electron/main.ts:519`).
- **Zoom guard on overlays:** `setZoomFactor` is guarded by `Math.abs(...) > 0.001` (`electron/context-surface.ts:360,367`, `electron/split-drop-surface.ts:325`).
- **Lean preload scripts:** `electron/preload.ts`, `context-surface-preload.ts`, `repair-surface-preload.ts`, and `screen-access-preload.ts` import only `electron` (`contextBridge`, `ipcRenderer`).
- **Main externalization:** `electron.vite.config.ts:7,12,20` applies `externalizeDepsPlugin()` and explicitly externalizes `electron`, `electron-playwright-mcp`, and native `electron-liquid-glass`.

---

## Executive Summary

Ordered by Priority (`P0` → `P1` → `P2`), then Impact / LOC ratio. `Exact LOC` is `+added / -removed / ~modified (net)`.

| # | Priority | Feature | Native Electron 39 API | Target File(s) | Exact LOC | Expected Impact |
|---:|:---:|---|---|---|---|---|
| 1 | **P0** | Filter shell `webRequest` hooks to `types: ['subFrame']` | `WebRequestFilter.types` | `electron/main.ts` | `+0 / -0 / ~2 (0)` | Eliminates main-process IPC blocking on every shell `fetch`/`xhr`, script, font, image, and CSS request |
| 2 | **P0** | Convert 11 fire-and-forget `handle`/`invoke` IPCs to `on`/`send` | `IpcMain.on` / `IpcRenderer.send` | `electron/main.ts`, `electron/preload.ts` | `+0 / -10 / ~34 (-10)` | Removes Promise + reply-clone overhead on resize, cursor, drag-preview, and surface-update hot paths |
| 3 | **P0** | Stop `removeChildView`/`addChildView` churn, double `layout()`, unguarded layout IPCs & material thrash | `View.children`, `View.addChildView`, `View.getBounds`, `View.setBounds` | `electron/main.ts`, `electron/context-surface.ts`, `electron/repair-surface.ts`, `electron/split-drop-surface.ts` | `+25 / -15 / ~11 (+10)` | Eliminates 4× native layer detach/reattach, duplicate layouts, and theme writes on every resize / DOM mutation |
| 4 | **P0** | Default `backgroundThrottling: true` on overlays & automation views | `WebPreferences.backgroundThrottling`, `WebContents.setBackgroundThrottling` | `electron/main.ts`, `electron/context-surface.ts`, `electron/repair-surface.ts`, `electron/split-drop-surface.ts` | `+0 / -3 / ~4 (-3)` | Lets Chromium throttle detached overlay/automation renderers and stops forced full-window frame pumping |
| 5 | **P0** | Enable main-process compile cache & hoist `requestSingleInstanceLock()` above MCP init | `node:module.enableCompileCache`, `app.requestSingleInstanceLock` | `electron/main.ts` | `+5 / -4 / ~1 (+1)` | Cuts cold main-process parse/compile time and prevents second instances from booting MCP/switches |
| 6 | **P0** | Direct `MessageChannelMain` bridge between shell & `ContextSurface` views | `MessageChannelMain`, `WebContents.postMessage`, `IpcRenderer.postMessage` | `electron/context-surface.ts`, `electron/context-surface-preload.ts`, `electron/main.ts`, `electron/preload.ts` | `+45 / -30 / ~8 (+15)` | Eliminates 4-hop action RPCs and triple structured cloning of 6 Zustand stores through main process |
| 7 | **P1** | Guard duplicate `SplitDropSurface.preview` & replace `offsetWidth` reflow with WAAPI | `WebContentsView`, `Element.animate` | `electron/split-drop-surface.ts` | `+2 / -3 / ~1 (-1)` | Eliminates repeated IPC/JS work on intra-zone drag events and forced synchronous reflow per zone switch |
| 8 | **P1** | Coalesce `tabsManager.emitTabsUpdated()` & fast-path `validateIpcSender` | `WebContents.send`, `WebFrameMain.url` | `electron/main.ts` | `+11 / -4 / ~1 (+7)` | Collapses multi-emit tab bursts to 1 IPC frame and removes per-IPC `new URL()` allocation |
| 9 | **P1** | Batch `tabs:get-context` (3→1 `executeJavaScript`) & `insertCSS` for `browser:set-agent-cursor` | `WebContents.executeJavaScript`, `WebContents.insertCSS` | `electron/main.ts` | `+16 / -18 / ~2 (-2)` | Cuts `tabs:get-context` round-trips 3× and removes ~1.5 KB script re-parse/DOM query per cursor waypoint |
| 10 | **P1** | Async FS + HTTP cache headers in `serveRenderer()`, `v8CacheOptions: 'bypassHeatCheck'`, & parallel `whenReady` | `WebPreferences.v8CacheOptions`, `session.setCodeCachePath`, `node:fs/promises` | `electron/main.ts` | `+14 / -9 / ~6 (+5)` | Enables cross-launch bytecode caching on `Ren.app` chunks, removes sync `statSync`, and parallelizes boot |
| 11 | **P1** | Smaller `toJPEG` thumbnails in `pickScreenShareSource` & raw `Uint8Array` option in `browser:screenshot` | `desktopCapturer.getSources`, `NativeImage.toJPEG` | `electron/main.ts`, `electron/preload.ts` | `+5 / -3 / ~5 (+2)` | Cuts screen-picker pixels 2.25×, avoids slow PNG `toDataURL()`, and eliminates +33% base64 IPC bloat |
| 12 | **P1** | Replace remaining sync FS & blocking `setDockIcon()` with async `fs/promises` + `createFromBuffer` | `NativeImage.createFromBuffer`, `node:fs/promises` | `electron/main.ts` | `+15 / -13 / ~5 (+2)` | Removes 7 sync disk calls (`readFileSync`, `existsSync`, `mkdirSync`, `openSync`, `createFromPath`) on startup |
| 13 | **P2** | Disable `spellcheck: false` on non-editable overlay surfaces | `WebPreferences.spellcheck` | `electron/repair-surface.ts`, `electron/split-drop-surface.ts`, `electron/screen-access-surface.ts` | `+3 / -0 / ~0 (+3)` | Skips spellcheck initialization & dictionary memory (especially Win/Linux Hunspell) on display-only overlays |
| 14 | **P2** | Offload packaged `serveRenderer()` HTTP server to `utilityProcess.fork()` | `utilityProcess.fork`, `process.parentPort` | `electron/renderer-server.ts` (new), `electron/main.ts`, `electron.vite.config.ts` | `+28 / -35 / ~1 (-7)` | Moves packaged static-asset HTTP parsing and file streaming completely off the main event loop |

---

## Detailed Recommendations

### 1. Filter shell `webRequest` hooks to `types: ['subFrame']` — **P0**

- **Native API & Docs:** `WebRequest.onBeforeSendHeaders` (`electron.d.ts:18644`), `WebRequest.onHeadersReceived` (`electron.d.ts:18677`), `WebRequestFilter.types` (`electron.d.ts:18711-18731`). Docs: https://electronjs.org/docs/api/web-request, https://electronjs.org/docs/api/structures/web-request-filter
- **Current Gap:** `electron/main.ts:1342-1392` registers `{ urls: ['*://*/*'] }` with no `types` filter on `win.webContents.session`. Lines `1347` and `1373` immediately pass through every request except `subFrame` (and YouTube embed iframe URLs described at `main.ts:1339`), yet Chromium still stalls every shell `fetch`/`xhr`, `script`, `stylesheet`, `font`, `image`, `media`, `webSocket`, and `mainFrame` request on a main-process callback round-trip.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts:1343
    { urls: ['*://*/*'], types: ['subFrame'] },
// electron/main.ts:1371
    { urls: ['*://*/*'], types: ['subFrame'] },
```
- **Exact LOC Required:** `+0 added / -0 removed / ~2 modified (0 net)`. Cannot be shorter because both `onBeforeSendHeaders` and `onHeadersReceived` have independent `WebRequestFilter` arguments.
- **Impact & Caveats:** Eliminates main-process network interception overhead for all non-iframe shell traffic (Supabase API calls, SSE streams, fonts, JS chunks, images). If `<object>`/`<embed>` YouTube tags are ever rendered inside `ron://read`, add `'object'` to `types`.

---

### 2. Convert 11 fire-and-forget `ipcMain.handle` / `ipcRenderer.invoke` channels to `on` / `send` — **P0**

- **Native API & Docs:** `IpcMain.on` (`electron.d.ts:8776`) and `IpcRenderer.send` (`electron.d.ts:9072`), vs `IpcMain.handle` (`electron.d.ts:8761`) and `IpcRenderer.invoke` (`electron.d.ts:9002`). `electron.d.ts:8988` explicitly notes: *"If you do not need a response to the message, consider using `ipcRenderer.send`."* Docs: https://electronjs.org/docs/api/ipc-main, https://electronjs.org/docs/api/ipc-renderer
- **Current Gap:** Zero callers in `src/` await any of these 11 channels (`browser:set-panel-open`, `browser:set-side-inset`, `browser:set-drawer-height`, `browser:set-chrome-height`, `browser:set-sidebar-width`, `browser:set-agent-cursor`, `interests:set-menu`, `interests:set-inset`, `context-surface:update`, `repair-surface:update`, `tabs:preview-split-drop`), verified across `src/layouts/BrowserLayout.tsx:92,202`, `src/components/navigation/Sidebar.tsx:110,118`, `src/components/shared/AgentCursor.tsx:30`, `src/components/chrome/TabBar.tsx:462`, `src/components/chrome/SplitWorkspace.tsx:294`, `src/components/agent-panel/RepairBridge.tsx:27`, and `src/components/interests/ContextSurfaceBridge.tsx:193`. Handlers live at `electron/main.ts:2070-2130, 2170-2239, 2286-2291` and senders at `electron/preload.ts:87-90, 100-102, 108-109, 123, 130, 218`.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts — replace handle -> on, drop { success } replies on all 11 handlers (lines 2070-2084, 2099, 2170-2239, 2286-2291)
ipcMain.on('browser:set-panel-open', (event, isOpen: boolean) => {
  if (!validateIpcSender(event.senderFrame)) return
  isAgentPanelOpen = Boolean(isOpen)
  updateWebContentsViewBounds()
})
ipcMain.on('browser:set-side-inset', (event, width: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  hasExplicitSideInset = true
  rightSideInset = Number.isFinite(width) && width > 0 ? width : 0
  isAgentPanelOpen = rightSideInset > 0
  updateWebContentsViewBounds()
})
ipcMain.on('browser:set-agent-cursor', (event, point: { x?: number; y?: number } | null) => { // body unchanged (line 2099)
ipcMain.on('browser:set-drawer-height', (event, height: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  drawerHeight = Number.isFinite(height) && height >= 0 ? height : COLLAPSED_DRAWER_HEIGHT
  updateWebContentsViewBounds()
})
ipcMain.on('browser:set-chrome-height', (event, height: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  chromeHeight = Number.isFinite(height) && height > 0 ? height : CHROME_HEIGHT
  updateWebContentsViewBounds()
})
ipcMain.on('browser:set-sidebar-width', (event, width: number) => {
  if (!validateIpcSender(event.senderFrame)) return
  sidebarWidth = Number.isFinite(width) && width > 0 ? width : 0
  updateWebContentsViewBounds()
})
ipcMain.on('interests:set-menu', (event, payload: InterestMenuPayload) => {
  if (!validateIpcSender(event.senderFrame)) return
  if (!payload || !Array.isArray(payload.interests)) return
  interestMenu = { interests: payload.interests, stories: Array.isArray(payload.stories) ? payload.stories : [], agents: Array.isArray(payload.agents) ? payload.agents : [] }
})
ipcMain.on('interests:set-inset', (event, _width: number) => {
  if (!validateIpcSender(event.senderFrame)) return
})
ipcMain.on('context-surface:update', (event, state: ContextSurfaceSnapshot) => {
  if (!validateIpcSender(event.senderFrame) || !mainWindow || event.senderFrame !== mainWindow.webContents.mainFrame) return
  if (!state || typeof state !== 'object' || !('layout' in state)) return
  contextSurface.update(state)
})
ipcMain.on('repair-surface:update', (event, state: RepairSurfaceState) => {
  if (!validateIpcSender(event.senderFrame) || !mainWindow || event.senderFrame !== mainWindow.webContents.mainFrame) return
  if (!state || typeof state !== 'object' || !('repair' in state)) return
  repairSurface.update(state)
})
ipcMain.on('tabs:preview-split-drop', (event, zone: SplitDropZone | null) => {
  if (!validateIpcSender(event.senderFrame)) return
  const validZones = new Set<string>(['regroup', 'left', 'right', 'topLeft', 'bottomLeft', 'topRight', 'bottomRight'])
  splitDropSurface.preview(typeof zone === 'string' && validZones.has(zone) ? zone : null)
})
// electron/preload.ts — lines 87-88, 90, 100-102, 108-109, 123, 130, 218: replace ipcRenderer.invoke -> ipcRenderer.send
```
- **Exact LOC Required:** `+0 added / -10 removed / ~34 modified (-10 net)` (`main.ts`: 11 `handle`→`on`, 12 early-return lines `2071,2078,2180,2188,2195,2196,2206,2213,2215,2235,2236,2287` stripped of `{ success: false }`, 10 trailing `return { success: true }` lines `2074,2083,2174,2183,2191,2202,2208,2217,2238,2290` removed; `preload.ts`: 11 `invoke`→`send`). Cannot be shorter while retaining sender validation and type guards on all 11 channels.
- **Impact & Caveats:** Eliminates per-call Promise allocation, reply-message routing, and `{ success: true }` structured cloning on every layout, cursor, drag, and store-mirror event. Update `src/pages/types/electron.ts:42-63,160` return types to `void` if keeping strict types (TypeScript allows `void` on `void fn()` callers).

---

### 3. Eliminate `removeChildView`/`addChildView` churn, double `layout()`, unguarded layout IPCs & `syncWindowMaterial` thrashing — **P0**

- **Native API & Docs:** `View.children` (`electron.d.ts:15224`), `View.addChildView(view, index?)` (`electron.d.ts:15170` — *"If the same View is added to a parent which already contains it, it will be reordered such that it becomes the topmost view."*), `View.getBounds()` (`electron.d.ts:15174`), `View.setBounds(bounds)` (`electron.d.ts:15218`), `View.setBorderRadius(radius)` (`electron.d.ts:15217`). Docs: https://electronjs.org/docs/api/view
- **Current Gap:**
  1. `src/layouts/BrowserLayout.tsx:207-214` observes `document.body` mutations (`childList`/`subtree`/attributes) and calls `setChromeHeight(bottom)` on every animation frame, yet `electron/main.ts:2179-2192,2070-2084,2170-2175` never skip unchanged values.
  2. `electron/main.ts:201-208` calls `syncVisibleViews()` (which calls `raiseAllOverlays()`, and each overlay's `raise()` calls `layout()`), then calls `repairSurface.layout()`, `contextSurface.layout()`, and `splitDropSurface.layout()` a **second time** in the same tick.
  3. `context-surface.ts:294-295`, `repair-surface.ts:135-136`, and `split-drop-surface.ts:316-317` unconditionally call `removeChildView(view)` + `addChildView(view)` even when z-order is already topmost, detaching native `NSView`/compositor layers unnecessarily.
  4. `main.ts:538-539,551-552,574-575` calls `setBorderRadius()` and `setBounds()` unconditionally on every sync/resize tick; `main.ts:585` calls `syncWindowMaterial()` (`win.setBackgroundColor` / `win.setWindowButtonVisibility` in `window-material.ts:51,56,62`) even when `(theme, dark, clearSplitShell)` haven't changed.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts — shared helpers (add near line 195)
function setBoundsIfChanged(view: WebContentsView, next: Electron.Rectangle): void {
  const cur = view.getBounds()
  if (cur.x !== next.x || cur.y !== next.y || cur.width !== next.width || cur.height !== next.height) view.setBounds(next)
}
const viewRadii = new WeakMap<WebContentsView, number>()
function setRadiusIfChanged(view: WebContentsView, r: number): void {
  if (viewRadii.get(view) === r) return
  viewRadii.set(view, r); view.setBorderRadius(r)
}
// Replace updateWebContentsViewBounds() (lines 201-208): raiseAllOverlays() already lays out each overlay once.
function updateWebContentsViewBounds(): void {
  contextSurface.syncZoom()
  splitDropSurface.syncZoom()
  tabsManager.updateActiveViewBounds()
}
// In syncVisibleViews (lines 538-539, 551-552, 574-575): use setRadiusIfChanged / setBoundsIfChanged.
// In syncWindowMaterial() (line 1957): cache last key so resize ticks never call setBackgroundColor/setWindowButtonVisibility.
let lastMaterialKey = ''
function syncWindowMaterial(): void {
  if (!mainWindow || mainWindow.isDestroyed()) return
  const dark = currentTheme === 'dark' || (currentTheme === 'system' && nativeTheme.shouldUseDarkColors)
  const clearSplitShell = isShellMounted && tabsManager.split.mode !== 'single'
  const key = `${currentTheme}:${dark}:${clearSplitShell}`
  if (key === lastMaterialKey) return
  lastMaterialKey = key
  if (process.platform === 'darwin') nativeTheme.themeSource = currentTheme === 'system' ? 'system' : dark ? 'dark' : 'light'
  void applyWindowMaterial(mainWindow, currentTheme, dark, clearSplitShell).catch((error) => console.warn('[glass] could not apply window material:', error))
}
// Reset lastMaterialKey = '' inside win.on('closed') (line 1440).
// Guard layout IPCs (lines 2070-2084, 2170-2192): skip updateWebContentsViewBounds() when value is unchanged, e.g.:
const next = Number.isFinite(height) && height > 0 ? height : CHROME_HEIGHT
if (next === chromeHeight) return
chromeHeight = next
// In context-surface.ts:292-296, repair-surface.ts:135-136, split-drop-surface.ts:316-317 — reorder only if not topmost (no removeChildView):
const kids = content.children
if (kids[kids.length - 1] !== view) content.addChildView(view)
// (In context-surface.ts:298-305, check tail pair [kids[len-2], kids[len-1]] before calling content.addChildView on each view.)
```
- **Exact LOC Required:** `+25 added / -15 removed / ~11 modified (+10 net)` (`+25`: 9 helper lines + 1 `lastMaterialKey` + 4 key-check lines + 1 reset + 5 IPC guards + 5 overlay tail-check lines; `-15`: 3 duplicate `layout()` calls in `updateWebContentsViewBounds` + 3 `removeChildView` lines + 6 replaced `raise`/`material` lines + 3 redundant `setBorderRadius`/`setBounds` calls merged into helpers; `~11`: 6 `setBounds`/`setBorderRadius` call sites + 5 IPC lines). Cannot be shorter without dropping z-order preservation, stale-material cache invalidation on window reopen, or per-axis bounds equality.
- **Impact & Caveats:** Eliminates native view detach/reattach flashes and compositor relayouts during window drag-resizing and streaming DOM updates in the shell. Keep `removeChildView` strictly for *detaching* hidden views (`detach()`, `syncVisibleViews`), never for reordering. Note: `lastMaterialKey` must be cleared in `win.on('closed')` so macOS dock-reopen re-applies window vibrancy.

---

### 4. Default `backgroundThrottling: true` on overlays & automation views — **P0**

- **Native API & Docs:** `WebPreferences.backgroundThrottling?: boolean` (`electron.d.ts:18381` — *"When at least one webContents displayed in a single browserWindow has disabled `backgroundThrottling` then frames will be drawn and swapped for the whole window and other webContents displayed by it. Defaults to `true`."*) and `WebContents.setBackgroundThrottling(allowed: boolean)` (`electron.d.ts:17653`). Docs: https://electronjs.org/docs/api/structures/web-preferences, https://electronjs.org/docs/api/web-contents
- **Current Gap:** `electron/main.ts:811` (`ensureView`), `electron/context-surface.ts:387`, `electron/repair-surface.ts:167`, and `electron/split-drop-surface.ts:399` all hardcode `backgroundThrottling: false`. Furthermore, `electron/main.ts:920` (`materializeView`) forces `setBackgroundThrottling(false)` on detached background automation views (`visible: false`). None of the overlay classes re-enable throttling on `detach(false)`, so Chromium keeps pumping frames and running animations (e.g., `split-drop-surface.ts:94`) while invisible or minimized.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts:811, context-surface.ts:387, repair-surface.ts:167, split-drop-surface.ts:399
backgroundThrottling: true,
// electron/main.ts:919-921 — delete the 3-line block forcing setBackgroundThrottling(false) on detached automation views.
```
- **Exact LOC Required:** `+0 added / -3 removed / ~4 modified (-3 net)`. Cannot be shorter because all 4 `WebContentsView` constructors independently override Electron's `true` default.
- **Impact & Caveats:** Stops Chromium from pumping frames for the entire `BrowserWindow` when hidden/occluded or minimized, reducing idle CPU/GPU and laptop battery drain. Active visible tabs already stay unthrottled (and `syncVisibleViews` still explicitly toggles `false`/`true` on visible/hidden tab views at `main.ts:519,537,550,573`). Caveat: if Playwright automation runs a timer-heavy script in an *unattached* `about:blank` view expecting unthrottled `requestAnimationFrame`, toggle `setBackgroundThrottling(false)` only inside the automation action itself rather than permanently at creation.

---

### 5. Enable `node:module` compile cache & hoist `requestSingleInstanceLock()` above MCP bootstrap — **P0**

- **Native API & Docs:** Node.js `enableCompileCache(cacheDir?)` from `node:module` (built into Electron `39.8.10`'s Node `22.22.1`; verified `typeof require('node:module').enableCompileCache === 'function'`) and `app.requestSingleInstanceLock()` (`electron.d.ts:1513`). Docs: https://electronjs.org/docs/api/app, https://nodejs.org/api/module.html#moduleenablecompilecachecachedir
- **Current Gap:** `electron/main.ts:1-14` imports and executes `registerElectronPlaywrightMcp(...)` (`main.ts:137-143`) with no V8 main-process compile cache and **before** `app.setPath('userData', ...)` (`main.ts:1666`) and `app.requestSingleInstanceLock()` (`main.ts:1800`). Every cold start re-parses and compiles `dist/electron/index.js` and the externalized `electron-playwright-mcp` / `fastmcp` / `playwright` graph, and every secondary instance (e.g., clicking a link while Ren runs) runs MCP setup before exiting at `main.ts:1801`.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts — immediately after line 46 (before registerElectronPlaywrightMcp), removing lines 1666, 1800-1801, 1850
import { enableCompileCache } from 'node:module'
app.setPath('userData', join(app.getPath('appData'), 'ronbrowser-rebuilt'))
enableCompileCache(join(app.getPath('userData'), 'main-compile-cache'))
const singleInstance = app.requestSingleInstanceLock()
if (!singleInstance) app.exit(0)
const mcpPromise = singleInstance ? registerElectronPlaywrightMcp({ /* unchanged options */ }) : null
```
- **Exact LOC Required:** `+5 added / -4 removed / ~1 modified (+1 net)` (`+5`: `enableCompileCache` import + call, hoisted `app.setPath`, hoisted `requestSingleInstanceLock`, and `if (!singleInstance) app.exit(0)`; `-4`: removed original lines `1666`, `1800-1801`, `1850`; `~1`: guarded `mcpPromise` line `137`). Cannot be shorter because `userData` must be set before scoping both the compile cache and Chromium's single-instance lock directory.
- **Impact & Caveats:** Persists V8 bytecode for the main process and external CommonJS/ESM deps across reboots (unlike no-arg `os.tmpdir()` cache). Caveat: `electron-vite` compiles `electron/main.ts` to CommonJS (`dist/electron/index.js`), so placing `enableCompileCache` before heavy requires works in place; if the main bundle is ever converted to pure ESM, move `enableCompileCache` into a tiny `bootstrap.ts` before `await import('./main')` so static imports don't hoist ahead of it.

---

### 6. Direct `MessageChannelMain` bridge between shell and `ContextSurface` views — **P0**

- **Native API & Docs:** `MessageChannelMain` (`electron.d.ts:9504-9516`), `MessagePortMain` (`electron.d.ts:9518-9552`), `WebContents.postMessage(channel, message, transfer?)` (`electron.d.ts:17522`), `IpcRenderer.postMessage(channel, message, transfer?)` (`electron.d.ts:9038`). Docs: https://electronjs.org/docs/api/message-channel-main
- **Current Gap:** Every snapshot from `src/components/interests/ContextSurfaceBridge.tsx:193-196` clones 6 full Zustand slices (`interests`, `contextAgent`, `discovery`, `projects`, `auth`, `theme`) into main (`electron/main.ts:2211-2218`), which clones it **again** into `widgetView` and **again** into `discoveryView` (`electron/context-surface.ts:482-492`). Every user action inside `widgetView`/`discoveryView` executes a **4-hop round-trip** via main's `pendingContextBridgeCalls` map (`electron/main.ts:996-1015, 2220-2231`, `electron/context-surface.ts:85-109`).
- **Native Implementation (Direct as Written):**
```ts
// electron/context-surface.ts — add method called once on each view's 'did-finish-load' (line 428)
private connectPort(surface: 'widget' | 'discovery', view: WebContentsView): void {
  const win = this.host.window()
  if (!win || win.isDestroyed() || win.webContents.isDestroyed() || view.webContents.isDestroyed()) return
  const { port1, port2 } = new MessageChannelMain()
  win.webContents.postMessage('context-surface:port', { surface }, [port1])
  view.webContents.postMessage('context-surface:port', { surface }, [port2])
}
// electron/context-surface.ts — send only { layout } on context-surface:update; delete sendToView/sendToViews/pendingContextBridgeCalls/action-result IPCs.
// electron/context-surface-preload.ts — keep MessagePort private inside preload (never expose raw port across contextBridge)
let shellPort: MessagePort | null = null
let seq = 0
const pending = new Map<number, (v: unknown) => void>()
ipcRenderer.on('context-surface:port', (event) => {
  shellPort?.close()
  shellPort = event.ports[0] ?? null
  if (!shellPort) return
  shellPort.onmessage = ({ data }) => {
    if (data?.kind === 'state') {
      hasLatestState = true; latestState = data.state
      for (const listener of listeners) listener(data.state)
    } else if (data?.kind === 'reply') {
      pending.get(data.id)?.(data.result); pending.delete(data.id)
    }
  }
  shellPort.start()
})
const rpc = (kind: 'action' | 'send-to-issue', payload: unknown) =>
  shellPort ? new Promise((resolve) => {
    const id = ++seq; pending.set(id, resolve); shellPort!.postMessage({ kind, id, payload })
  }) : Promise.resolve(null)
// Replace dispatch / sendToIssue with (action) => rpc('action', action) and (payload) => rpc('send-to-issue', payload).
// electron/preload.ts — accept shell-side ports and relay directly in preload
const surfacePorts = new Map<string, MessagePort>()
ipcRenderer.on('context-surface:port', (event, meta: { surface: string }) => {
  const port = event.ports[0]
  if (!port) return
  surfacePorts.get(meta.surface)?.close()
  surfacePorts.set(meta.surface, port)
  port.onmessage = ({ data }) => {
    if (data?.kind === 'action' || data?.kind === 'send-to-issue') {
      const reply = (result: unknown) => port.postMessage({ kind: 'reply', id: data.id, result })
      for (const cb of data.kind === 'action' ? ctxActionCbs : ctxIssueCbs) cb({ requestId: String(data.id), payload: data.payload, reply })
    }
  }
  port.start()
  if (lastSurfaceState !== null) port.postMessage({ kind: 'state', state: lastSurfaceState })
})
// In preload setContextSurface(state): post { kind: 'state', state } to each active port in surfacePorts, and send only { layout } to main.
```
- **Exact LOC Required:** `+45 added / -30 removed / ~8 modified (+15 net)` (`+45`: 7 in `connectPort`, 20 in `context-surface-preload.ts`, 18 in `preload.ts`; `-30`: `pendingContextBridgeCalls` + `invokeShellContextBridge` + `clearPendingContextBridgeCalls` + `context-surface:action-result` in `main.ts` [~23 lines], `sendToView`/`sendToViews` in `context-surface.ts` [~7 lines]; `~8`: `did-finish-load` call, `dispatch`/`sendToIssue` wrappers, `setContextSurface` call). Cannot be shorter without leaking raw `MessagePort` objects across `contextBridge` or breaking `render-process-gone` reconnection.
- **Impact & Caveats:** Cuts main-process serialization of 6 Zustand stores to **zero** (main receives only the tiny 5-boolean `layout` object) and halves action RPC latency from 4 IPC hops to 2 direct renderer-to-renderer hops. Caveat: preserve `handingOffToPanel` focus handoff by having `context-surface-preload.ts` send a 1-flag `ipcRenderer.send('context-surface:focus-panel')` when `action.type` opens the Agent Panel, and close ports on `render-process-gone` so stale promises settle with `null`. Note `port.start()` is mandatory when assigning `onmessage` via Electron `ipcRenderer` transfer (`electron.d.ts:9548-9551`).

---

### 7. Guard duplicate `SplitDropSurface.preview` & replace `offsetWidth` reflow with WAAPI — **P1**

- **Native API & Docs:** `WebContentsView` (`electron.d.ts:17919`), `WebContents.executeJavaScript` (`electron.d.ts:17240`), Chromium Web Animations API (`Element.animate`). Docs: https://electronjs.org/docs/api/web-contents-view
- **Current Gap:** `electron/split-drop-surface.ts:299-310` re-runs `ensure()`, `syncZoom()`, `updateHud()`, `layout()`, and `raise()` on every `preview(zone)` IPC call even when `zone === this.activeZone` (repeated `dragover`/`pointermove` events inside the same drop zone). Inside `window.__setDropHud` (`electron/split-drop-surface.ts:245-247`), `box.style.animation = 'none'; void box.offsetWidth; box.style.animation = '';` forces a synchronous layout reflow on every zone hover.
- **Native Implementation (Direct as Written):**
```ts
// electron/split-drop-surface.ts:245-247 — replace forced reflow with compositor-only WAAPI
        box.animate([{ opacity: 0, transform: 'scale(0.988)' }, { opacity: 1, transform: 'scale(1)' }], { duration: 140, easing: 'cubic-bezier(0.16, 1, 0.3, 1)' });
// electron/split-drop-surface.ts:299-300 — short-circuit unchanged zone before touching view or IPC
  preview(zone: SplitDropZone | null): void {
    if (zone === this.activeZone) return
    this.activeZone = zone
```
- **Exact LOC Required:** `+2 added / -3 removed / ~1 modified (-1 net)` (`+2`: guard line + WAAPI line; `-3`: old lines `245-247`; `~1`: `box` CSS rule drops `animation: frameEnter ...` line `94` so it doesn't double-animate). Cannot be shorter while retaining enter animation and zone idempotency.
- **Impact & Caveats:** Eliminates forced synchronous layout and redundant `executeJavaScript` + `setBounds` calls during tab drag-to-split gestures. Respect `prefers-reduced-motion` by guarding `if (!matchMedia('(prefers-reduced-motion: reduce)').matches)` if desired (add 1 line).

---

### 8. Coalesce `tabsManager.emitTabsUpdated()` & fast-path `validateIpcSender` — **P1**

- **Native API & Docs:** `WebContents.send` (`electron.d.ts:17618`), `WebFrameMain.url`. Docs: https://electronjs.org/docs/api/web-contents, https://electronjs.org/docs/api/web-frame-main
- **Current Gap:**
  - `electron/main.ts:948-950` emits `tabs:updated` synchronously with a freshly mapped `this.list()` array on every `create`, `switch`, `splitTab`, `close`, `did-navigate`, `page-title-updated`, and `page-favicon-updated`. Opening or switching a tab triggers 2–5 redundant IPC array serializations in one turn.
  - `electron/main.ts:146-150` (`validateIpcSender`) allocates and parses `new URL(frame.url)` on **every single IPC call** across `main.ts` (including drag, cursor, and layout events).
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts:146-150 — zero-allocation prefix check with exact origin boundary guard
function validateIpcSender(frame: Electron.WebFrameMain | null): boolean {
  if (!frame) return false
  const raw = frame.url
  if (raw.startsWith('file://')) return true
  const origin = process.env['ELECTRON_RENDERER_URL']
  if (!origin || !raw.startsWith(origin)) return false
  const next = raw.charCodeAt(origin.length)
  return Number.isNaN(next) || next === 47 || next === 63 || next === 35 // '/', '?', '#'
}
// electron/main.ts:948-950 — add field `private tabsDirty = false` and coalesce emit bursts
  emitTabsUpdated() {
    if (this.tabsDirty) return
    this.tabsDirty = true
    queueMicrotask(() => {
      this.tabsDirty = false
      mainWindow?.webContents.send('tabs:updated', this.list())
    })
  }
```
- **Exact LOC Required:** `+11 added / -4 removed / ~1 modified (+7 net)`. Cannot be shorter because the delimiter check (`'/'`, `'?'`, `'#'`, end-of-string) is mandatory to prevent prefix spoofing (e.g., `http://localhost:5173.evil.com`), and `tabsDirty` prevents duplicate microtasks.
- **Impact & Caveats:** Eliminates burst serialization of tab lists during navigation and removes `new URL()` heap allocations on every IPC message. Check `origin` has no trailing slash (true for Vite URLs and `serveRenderer()` at `main.ts:1704`).

---

### 9. Batch `tabs:get-context` (3→1 `executeJavaScript`) & `insertCSS` for `browser:set-agent-cursor` — **P1**

- **Native API & Docs:** `WebContents.executeJavaScript(code, userGesture?)` (`electron.d.ts:17240`), `WebContents.insertCSS(css, options?)` (`electron.d.ts:17388`). Docs: https://electronjs.org/docs/api/web-contents
- **Current Gap:**
  - `electron/main.ts:2316-2327` (`tabs:get-context`) awaits **3 sequential** `webContents.executeJavaScript()` calls (`innerText`, `outerHTML`, `meta` tags) — 3× IPC round-trips and 3× V8 evaluations — and `main.ts:2295` allocates `tabsManager.list()` just to check whether `tabId` exists. (`browser:get-panel-context` at `main.ts:2352` already batches into 1.)
  - `electron/main.ts:2099-2130` (`browser:set-agent-cursor`) compiles & runs a ~1.5 KB script string on **every waypoint**, re-checking `<style>`, re-serializing `CURSOR_SVG`, and re-querying `matchMedia`.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts:2295 — lookup directly via TabsManager.get(id) (1-line getter: `get(id: string) { return this.tabs.get(id) }`)
  const tab = tabsManager.get(tabId)
// electron/main.ts:2313-2328 — collapse 3 sequential executeJavaScript calls into 1
  let pageText = '', pageHtml = '', metas: Array<{ name: string; content: string }> = []
  try {
    const snap = await webContents.executeJavaScript(`(() => {
      const safe = (fn, d) => { try { return fn() } catch { return d } };
      return {
        text: safe(() => document.body?.innerText ?? '', ''),
        html: safe(() => document.documentElement?.outerHTML ?? '', ''),
        metas: safe(() => Array.from(document.querySelectorAll('meta[name], meta[property]')).map(n => ({ name: n.getAttribute('name') || n.getAttribute('property') || '', content: n.getAttribute('content') || '' })).filter(e => e.name && e.content), []),
      };
    })()`) as { text: string; html: string; metas: Array<{ name: string; content: string }> }
    pageText = snap.text; pageHtml = snap.html; metas = snap.metas
  } catch { /* Detached or restricted document. */ }
// electron/main.ts:2099-2130 — inject cursor CSS once per WebContents (WeakSet) & move only transform
const cursorStyled = new WeakSet<Electron.WebContents>()
const CURSOR_CSS = '#ron-agent-cursor{position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;transition:transform 450ms cubic-bezier(.16,1,.3,1);animation:ron-cursor-breathe 5.5s ease-in-out infinite}@keyframes ron-cursor-breathe{0%,100%{opacity:.78}50%{opacity:1}}@media(prefers-reduced-motion:reduce){#ron-agent-cursor{transition:none;animation:none}}'
// Inside browser:set-agent-cursor handler:
  if (!cursorStyled.has(view.webContents)) {
    cursorStyled.add(view.webContents)
    void view.webContents.insertCSS(CURSOR_CSS).catch(() => cursorStyled.delete(view.webContents))
  }
  const tx = x != null && y != null ? `translate(${x - CURSOR_TIP}px,${y - CURSOR_TIP}px)` : null
  void view.webContents.executeJavaScript(
    tx ? `(n=>{if(!n){n=document.createElement('div');n.id='ron-agent-cursor';n.setAttribute('aria-hidden','true');n.innerHTML=${JSON.stringify(CURSOR_SVG)};document.documentElement.append(n)}n.style.transform=${JSON.stringify(tx)}})(document.getElementById('ron-agent-cursor'))`
       : `document.getElementById('ron-agent-cursor')?.remove()`
  ).catch(() => undefined)
```
- **Exact LOC Required:** `+16 added / -18 removed / ~2 modified (-2 net)`. Cannot be shorter because each DOM probe in `tabs:get-context` needs its own `try/catch` to match existing partial-failure semantics, and `insertCSS` requires `WeakSet` deduplication (plus clearing on `did-navigate` if a page resets stylesheets — note `did-navigate` clears injected CSS in Chromium, so swap to `cursorStyled.delete(wc)` on `did-start-navigation` if `isMainFrame`).
- **Impact & Caveats:** Cuts `tabs:get-context` IPC latency by ~66% (3 round-trips → 1) and shrinks per-waypoint cursor evaluation payload ~5× while moving `prefers-reduced-motion` handling to native CSS media queries.

---

### 10. Async FS + HTTP cache headers in `serveRenderer()`, `v8CacheOptions: 'bypassHeatCheck'`, & parallel `whenReady` — **P1**

- **Native API & Docs:** `WebPreferences.v8CacheOptions?: ('none' | 'code' | 'bypassHeatCheck' | 'bypassHeatCheckAndEagerCompile')` (`electron.d.ts:18575`), `session.setCodeCachePath(path)` (`electron.d.ts:12785` — note default `'code'` heuristic works automatically on `http(s)://` URLs when HTTP cache headers permit caching). Docs: https://electronjs.org/docs/api/structures/web-preferences, https://electronjs.org/docs/api/session
- **Current Gap:**
  1. `electron/main.ts:1680-1714` (`serveRenderer`) calls **sync `existsSync` + `statSync`** on the main thread for every static asset request and sends **no** `Cache-Control` or `ETag` header (`main.ts:1689`), preventing Chromium's HTTP disk cache & V8 bytecode cache from cleanly reusing immutable Vite `/assets/*.js` chunks across launches of packaged `Ren.app`.
  2. `mainWindow` (`electron/main.ts:1257-1264`) uses default `v8CacheOptions: 'code'`, which skips generating bytecode cache for the large React/Univer/TipTap/CodeMirror/Three.js bundle until Chromium's heat heuristic triggers across repeated launches.
  3. `electron/main.ts:1851-1868` awaits `serveRenderer()`, `cookies.set()`, `startDesktopLink()`, and `setDockIcon()` serially before calling `openMainWindow()`.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts:1263 — inside mainWindow webPreferences
        v8CacheOptions: 'bypassHeatCheck',
// electron/main.ts:1682-1691 — async stat + immutable cache for Vite hashed /assets/ (import `stat` from 'node:fs/promises')
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url ?? '/', 'http://localhost').pathname)
    const file = normalize(join(root, path === '/' ? 'index.html' : path))
    const info = file.startsWith(root + sep) ? await stat(file).catch(() => null) : null
    if (!info?.isFile()) { response.writeHead(404).end(); return }
    const cc = path.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache'
    response.writeHead(200, { 'Content-Type': RENDERER_TYPES[extname(file)] ?? 'application/octet-stream', 'Cache-Control': cc, 'Content-Length': info.size })
    createReadStream(file).pipe(response)
  })
// electron/main.ts:1859-1868 — run cookie + dock icon without blocking openMainWindow() (server URL must still resolve first)
      const cookieTask = renServerToken ? session.defaultSession.cookies.set({
        url: REN_SERVER, name: 'ren_token', value: renServerToken, secure: true, httpOnly: true, sameSite: 'no_restriction',
      }) : Promise.resolve()
      startDesktopLink(repo)
      await cookieTask
  // Note: move `void setDockIcon()` after `openMainWindow()` (no await needed).
```
- **Exact LOC Required:** `+14 added / -9 removed / ~6 modified (+5 net)`. Cannot be shorter because `path.startsWith('/assets/')` vs `'no-cache'` distinguishes immutable hashed JS chunks from `index.html` (which must revalidate after app updates).
- **Impact & Caveats:** Eliminates sync `statSync` stalls across dozens of parallel Vite chunk loads and enables V8 bytecode caching on first run for `Ren.app` (major cold-start win on Univer/TipTap/CodeMirror/Three.js chunks). Use `'bypassHeatCheck'` rather than `'bypassHeatCheckAndEagerCompile'` so unused code paths stay lazily compiled. Caveat: if Vite ever emits unhashed files under `/assets/`, switch to `ETag` (`"${info.size}-${Math.trunc(info.mtimeMs)}"`).

---

### 11. Smaller `toJPEG` thumbnails in `pickScreenShareSource` & raw `Uint8Array` fast path in `browser:screenshot` — **P1**

- **Native API & Docs:** `desktopCapturer.getSources(options)` (`electron.d.ts:7488`, `SourcesOptions` at `22549-22568`), `NativeImage.toJPEG(quality)` (`electron.d.ts:9758`). Docs: https://electronjs.org/docs/api/desktop-capturer, https://electronjs.org/docs/api/native-image
- **Current Gap:**
  - `electron/main.ts:1598-1606` (`pickScreenShareSource`) captures **480×300** thumbnails + `fetchWindowIcons: true` for every screen/window and synchronously runs PNG `source.thumbnail.toDataURL()` (zlib compression + base64) on the main thread for every source.
  - `electron/main.ts:2422` (`jpegDataUrl`) encodes JPEG to a **base64 string** (+33% IPC payload bloat + UTF-16 string cloning), even though `src/lib/context-api.ts:621` literally converts the returned data URL *back* to a `Blob`.
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts:1598-1606 — 2.25× fewer pixels + JPEG thumbnails instead of slow PNG toDataURL()
  const listed = await desktopCapturer.getSources({ types: ['screen', 'window'], thumbnailSize: { width: 320, height: 200 }, fetchWindowIcons: true })
  if (!listed.length || win.isDestroyed()) return null
  const sources: ScreenShareSource[] = listed.map((source) => ({
    id: source.id, name: source.name, kind: source.id.startsWith('screen:') ? 'screen' : 'window',
    thumbnail: source.thumbnail.isEmpty() ? '' : `data:image/jpeg;base64,${source.thumbnail.toJPEG(65).toString('base64')}`,
    icon: source.appIcon && !source.appIcon.isEmpty() ? source.appIcon.toDataURL() : '',
  }))
// electron/main.ts:2422 — expose raw JPEG bytes helper & optional binary channel (`browser:screenshot-bytes`) for Blob callers
const jpegBytes = (image: NativeImage, options?: ScreenshotOptions): Uint8Array => { /* lines 2406-2421, returning target.toJPEG(quality) */ }
// electron/preload.ts:84 — add sibling `screenshotBytes: (options?) => ipcRenderer.invoke('browser:screenshot-bytes', options) as Promise<Uint8Array>`
```
- **Exact LOC Required:** `+5 added / -3 removed / ~5 modified (+2 net)` (excluding the 1-line `ipcMain.handle('browser:screenshot-bytes', ...)` wrapper that delegates to the shared helper). Cannot be shorter while keeping existing `browser.screenshot()` data-URL compatibility for callers (`RonWriter.tsx:20`, `contextAgentStore.ts:433`).
- **Impact & Caveats:** Cuts screen-share thumbnail pixel capture by 55%, switches PNG zlib encode to ~5–10× faster JPEG encode (eliminating multi-second main-thread pauses when 20+ windows are open), and eliminates +33% base64 IPC overhead for Blob screenshot callers. Keep `appIcon.toDataURL()` (PNG) to preserve icon alpha transparency.

---

### 12. Replace remaining sync FS & blocking `setDockIcon()` with async `fs/promises` + `createFromBuffer` — **P1**

- **Native API & Docs:** `NativeImage.createFromBuffer(buffer, options?)` (`electron.d.ts:9629`), `node:fs/promises` (`access`, `mkdir`, `open`, `readFile`). Docs: https://electronjs.org/docs/api/native-image
- **Current Gap:** `electron/main.ts:1728-1752, 1781-1784, 1824-1834` performs 7 synchronous filesystem calls on the main thread during startup: `readFileSync(package.json)`, `existsSync(.env)` + `readFileSync(.env)`, `mkdirSync(logsDir)`, `openSync(desktop-link.log)` + `closeSync(log)`, `existsSync(arg)` in `linksIn`, and `existsSync` ×2 + `nativeImage.createFromPath` in `setDockIcon()` (blocking `openMainWindow()` at `main.ts:1867`).
- **Native Implementation (Direct as Written):**
```ts
// electron/main.ts — import { access, mkdir, open, readFile } from 'node:fs/promises'
async function builtFrom(): Promise<string | null> {
  const meta: unknown = JSON.parse(await readFile(join(app.getAppPath(), 'package.json'), 'utf8'))
  return typeof meta === 'object' && meta !== null && 'renRepo' in meta && typeof meta.renRepo === 'string' ? meta.renRepo : null
}
async function renToken(repo: string): Promise<string | null> {
  const raw = await readFile(join(repo, '.env'), 'utf8').catch(() => null)
  const token = raw ? /^REN_HUB_TOKEN=(.*)$/m.exec(raw)?.[1]?.trim().replace(/^(['"])(.*)\1$/, '$2') : null
  return token || null
}
async function startDesktopLink(repo: string): Promise<void> {
  if (appQuitting || desktopLink) return
  const logsDir = app.getPath('logs')
  await mkdir(logsDir, { recursive: true })
  const log = await open(join(logsDir, 'desktop-link.log'), 'a')
  const child = spawn(join(repo, 'venv', 'bin', 'python'), ['-m', 'agent.desktop_link'], { cwd: repo, env: process.env, stdio: ['ignore', log.fd, log.fd] })
  await log.close()
  // ... existing exit handler unchanged
}
async function setDockIcon(): Promise<void> {
  if (process.platform !== 'darwin' || !app.dock) return
  const file = renAppIconFile()
  if (file) app.dock.setIcon(nativeImage.createFromBuffer(await readFile(file)))
}
// Replace `openMainWindow()` ordering at lines 1867-1868: call `void setDockIcon()` after `await openMainWindow()`.
```
- **Exact LOC Required:** `+15 added / -13 removed / ~5 modified (+2 net)` (keeps `renAppIconFile()` cached once, converts `builtFrom`/`renToken`/`startDesktopLink`/`setDockIcon` to async, updates `whenReady` callers). Cannot be shorter without dropping error handling when `.env` is absent or leaking the log `FileHandle`.
- **Impact & Caveats:** Removes blocking main-thread disk I/O and PNG decoding from the critical path before `mainWindow` creation. `linksIn` (`main.ts:1781-1784`) only executes on launch/open-url with `argv` and can drop sync `existsSync` only if converted to async (trivial 2-line follow-up when `openLink` awaits it).

---

### 13. Disable `spellcheck: false` on non-editable overlay surfaces — **P2**

- **Native API & Docs:** `WebPreferences.spellcheck?: boolean` (`electron.d.ts:18560` — *"Whether to enable the builtin spellchecker. Default is `true`."*). Docs: https://electronjs.org/docs/api/structures/web-preferences
- **Current Gap:** `electron/repair-surface.ts:160-168`, `electron/split-drop-surface.ts:393-400`, and `electron/screen-access-surface.ts:119-126` host read-only/button-only UI with zero text inputs, yet inherit `spellcheck: true`.
- **Native Implementation (Direct as Written):**
```ts
// electron/repair-surface.ts:167, electron/split-drop-surface.ts:399, electron/screen-access-surface.ts:125
        spellcheck: false,
```
- **Exact LOC Required:** `+3 added / -0 removed / ~0 modified (+3 net)`. Cannot be shorter — 1 option line per isolated `WebContentsView` / `BrowserWindow`.
- **Impact & Caveats:** Skips spellcheck engine initialization and dictionary loading per overlay session. On macOS the OS spellchecker is used (`electron.d.ts:12652`), so savings are largest on Windows/Linux (avoids Hunspell dictionary checks/downloads). Do **not** set `spellcheck: false` on `mainWindow` or `contextSurface` (both contain editable prompt inputs).

---

### 14. Offload packaged `serveRenderer()` HTTP server to `utilityProcess.fork()` — **P2**

- **Native API & Docs:** `utilityProcess.fork(modulePath, args?, options?)` (`electron.d.ts:14973` — *"can only be called after the `ready` event has been emitted on `App`"*), `ForkOptions` (`electron.d.ts:20698-20755`), `process.parentPort.postMessage`. Docs: https://electronjs.org/docs/api/utility-process
- **Current Gap:** In packaged `Ren.app`, `electron/main.ts:1680-1714` runs the `http.Server` serving all renderer assets (with `asar: false` in `electron-builder.config.js:28`) directly on the **main process** event loop, competing with IPC routing, view resizing, shortcuts, and `electron-playwright-mcp` during cold boot and lazy chunk loads.
- **Native Implementation (Direct as Written):**
```ts
// electron/renderer-server.ts (new Vite main entry; add `'renderer-server': resolve(__dirname, 'electron/renderer-server.ts')` in electron.vite.config.ts:14)
import { createReadStream } from 'node:fs'
import { stat } from 'node:fs/promises'
import { createServer } from 'node:http'
import { extname, join, normalize, sep } from 'node:path'
const [root = '', portArg = '5173'] = process.argv.slice(2)
const TYPES: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.wasm': 'application/wasm' }
const server = createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url ?? '/', 'http://localhost').pathname)
  const file = normalize(join(root, path === '/' ? 'index.html' : path))
  const info = file.startsWith(root + sep) ? await stat(file).catch(() => null) : null
  if (!info?.isFile()) { res.writeHead(404).end(); return }
  res.writeHead(200, { 'Content-Type': TYPES[extname(file)] ?? 'application/octet-stream', 'Cache-Control': path.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache', 'Content-Length': info.size })
  createReadStream(file).pipe(res)
})
const listen = (p: number) => new Promise<string>((ok, fail) => {
  server.once('error', fail)
  server.listen(p, 'localhost', () => { const a = server.address(); a && typeof a !== 'string' ? ok(`http://localhost:${a.port}`) : fail(new Error('no port')) })
})
void listen(Number(portArg)).catch((e: NodeJS.ErrnoException) => e?.code === 'EADDRINUSE' ? listen(0) : Promise.reject(e)).then((url) => process.parentPort.postMessage(url))
// electron/main.ts — replace serveRenderer() (lines 1680-1714)
function serveRenderer(): Promise<string> {
  const child = utilityProcess.fork(join(__dirname, 'renderer-server.js'), [normalize(join(__dirname, '../renderer')), String(RENDERER_PORT)], { serviceName: 'Ren Renderer Server', stdio: 'ignore' })
  app.once('will-quit', () => child.kill())
  return new Promise((resolve, reject) => {
    child.once('message', (url: string) => resolve(url))
    child.once('exit', (code) => reject(new Error(`renderer-server exited (${code})`)))
  })
}
```
- **Exact LOC Required:** `+28 added / -35 removed / ~1 modified (-7 net)` (`+28`: 19-line `electron/renderer-server.ts` + 1-line `electron.vite.config.ts` entry + 8-line `serveRenderer()` wrapper; `-35`: original `main.ts:1680-1714`; `~1`: add `utilityProcess` to `main.ts:1` import). Copy the remaining MIME extensions from `main.ts:1672-1678` if serving audio/video/map assets. Cannot be shorter while retaining path-traversal guard, `EADDRINUSE` fallback, cache headers, and clean teardown.
- **Impact & Caveats:** Fully isolates packaged HTTP I/O from the main event loop. **Escalation tradeoff:** adds one utility process (~15–25 MB RSS); benchmark after Recommendation #10 (async `stat` + immutable `Cache-Control`) first and adopt #14 only if cold-boot main-thread traces still show HTTP contention.

---

## Evaluated & Explicitly Deferred / Do Not Change

- **`paintWhenInitiallyHidden: false` — DO NOT SET:** Breaks `ready-to-show` (verified `electron.d.ts:4529,6488-6490`: *"Setting this to `false` will cause the `ready-to-show` event to not fire."*).
- **`mainWindow` `transparent: !DISABLE_GPU` (`electron/main.ts:1250`):** Transparent windows carry extra compositor alpha-blending cost (`electron.d.ts:3912`), but keeping `transparent: true` enables live switching into Glass / `clearSplitShell` vibrancy (`electron/window-material.ts:40-68`) without destroying and recreating the window.
- **`protocol.handle('app', ...)` with `Privileges.codeCache: true` (`electron.d.ts:11031,22154`):** Deferred because `Ren.app` intentionally serves on `http://localhost:5173` (`electron/main.ts:1668-1670`) to share `localStorage` and satisfy the backend's localhost CORS allowlist; Recommendation #10 unlocks V8 bytecode caching on `http://localhost:5173` directly.
- **`quickAgentWindow` eager bundle (`src/main.tsx:5-6`):** Imports `App` alongside `QuickAgent` on `#quick`, inflating first `Alt+Space` launch time. That is a renderer Vite entry-split fix rather than an Electron SDK API change.

---

## Total LOC Rollup

| Tier | Items | Added | Removed | Modified | Net LOC |
|---|---:|---:|---:|---:|---:|
| **P0 only** | #1–#6 (6) | +75 | -62 | ~60 | **+13** |
| **P0 + P1** | #1–#12 (12) | +138 | -112 | ~80 | **+26** |
| **All items (P0 + P1 + P2)** | #1–#14 (14) | +169 | -147 | ~81 | **+22** |

*Note:* If adopting #14 (`utilityProcess.fork` for `serveRenderer()`), skip the overlapping `serveRenderer()` async-stat rewrite in #10 (keeping #10's `v8CacheOptions: 'bypassHeatCheck'` and parallel `whenReady()` ordering).
