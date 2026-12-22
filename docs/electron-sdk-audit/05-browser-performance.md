# 05 — Electron Browser Performance Audit

**Scope:** Web page loading, navigation, rendering, IPC/network overhead, tab switching, cache hygiene, Chromium flags, and lightweight profiling for Ren's `WebContentsView` tabs, shell window, overlay surfaces, and bundled `electron-playwright-mcp` automation hook.  
**Target Runtime:** Electron **39.8.10** (`Chromium 142.0.7444.265`, `Node.js 22.22.x`, `V8 14.2.231.22`) — verified against `/Users/tims-stuff/.gemini/antigravity/worktrees/ren-v5/node_modules/electron/electron.d.ts` (`ren-vps-native-fixes/package.json` declares `^39.2.7`).  
**Primary Codebase Paths:** `electron/` (`main.ts`, `context-surface.ts`, `repair-surface.ts`, `split-drop-surface.ts`, `screen-access-surface.ts`), `src/layouts/BrowserLayout.tsx`, and sibling package `/Users/tims-stuff/electron-playwright-mcp/src/electron/index.ts`.

---

## Current Baseline (Already Implemented — Not Re-Recommended)

| Area | Current Implementation | Citation |
|---|---|---|
| Headless / cloud GPU disable | Calls `app.disableHardwareAcceleration()` + `disable-gpu`, `disable-gpu-compositing`, `disable-software-rasterizer` when `RON_CLOUD_BROWSER=1` or `ELECTRON_DISABLE_GPU=1`. | `electron/main.ts:50-57` |
| History navigation API | Uses non-deprecated `webContents.navigationHistory.{canGoBack,canGoForward,goBack,goForward}()` (never deprecated `webContents.goBack()`). | `electron/main.ts:769-795` |
| Isolated-world selection read | Uses `executeJavaScriptInIsolatedWorld(1001, ...)` for `⌘/Ctrl+J` selection and double-click Ask menus. | `electron/main.ts:250,280` |
| Partial `setBackgroundThrottling` toggle | Calls `setBackgroundThrottling(true)` on hidden tabs and `false` on displayed tabs inside `syncVisibleViews()`. | `electron/main.ts:519,537,550,573` |
| Partial `View.setVisible` usage | Uses `child.setVisible(false/true)` only while the screen-share picker is open. | `electron/main.ts:1619-1646` |
| Guarded overlay `setZoomFactor` | Checks `Math.abs(getZoomFactor() - zoom) > 0.001` before calling `setZoomFactor(zoom)` on overlays. | `electron/context-surface.ts:356-372`, `electron/split-drop-surface.ts:321-329` |
| Persistent `tabSession` code cache (path bug noted in #3) | Calls `tabSession.setCodeCachePath(...)` after `app.setPath('userData', ...)` (though pointing at a colliding directory inside `createWindow()`). | `electron/main.ts:1401-1403,1666` |
| Non-blocking MCP startup | Defers `mcpPromise` and `ensureMcpAppSandbox()` without awaiting them before `BrowserWindow` creation. | `electron/main.ts:1234,1866` |
| Batched panel context read | `browser:get-panel-context` already combines `selectedText`, `pageText`, and `pageHtml` into one `executeJavaScript` call (unlike `tabs:get-context`). | `electron/main.ts:2352-2356` |
| bfcache page hygiene in shell | Zero `unload` event listeners across `src/`; one `beforeunload` unsaved-changes guard exists (`CanonicalIssueWorkspace.tsx:88`). `onHeadersReceived` is attached to `defaultSession`, not `tabSession`. | `src/components/projects/CanonicalIssueWorkspace.tsx:88`, `electron/main.ts:1370` |
| Session permission handlers | Deny-by-default handlers on `defaultSession`, `tabSession`, and overlay partitions. | `electron/main.ts:1299-1337,1405-1410` |
| HTTP origin continuity for packaged shell | Serves built renderer on `http://localhost:5173` (preserving `localStorage` origin and enabling Chromium V8 code cache for `http://` URLs natively). | `electron/main.ts:1668-1714` |
| Shell spellcheck assist | Brave-backed spellcheck/suggest already powers `PromptInput` and `AgentAnswer`. | `src/lib/text-assist.ts:3-86` |

---

## Executive Summary Table

Ordered by **Priority** (`P0` → `P1` → `P2`), then **Impact / LOC ratio**.

| # | Priority | Feature | Native Electron 39 API | Target File(s) | Exact LOC (`+` / `~` / `-`, net) | Expected Impact |
|---|---|---|---|---|---|---|
| 1 | P0 | Lazy-install `electron-playwright-mcp` `onBeforeRequest` mock hook | `session.webRequest.onBeforeRequest(filter, listener)` | `../electron-playwright-mcp/src/electron/index.ts` | `+1 / ~2 / -1` (net `0`) | Removes synchronous main-process IPC hop from 100% of web-tab requests during normal browsing |
| 2 | P0 | Filter `defaultSession.webRequest` hooks to `types: ['subFrame']` + exclude localhost | `WebRequestFilter` (`types`, `excludeUrls`) | `electron/main.ts` | `+5 / ~4 / -4` (net `+1`) | Eliminates 2 Mojo IPC hops per shell JS/CSS/font/image/XHR/SSE request |
| 3 | P0 | Hoist `tabSession.setCodeCachePath` to `whenReady()` & scope to partition dir | `session.setCodeCachePath(path)` | `electron/main.ts` | `+3 / ~0 / -3` (net `0`) | Ensures V8 code cache initializes once per process, scoped under `Partitions/default` |
| 4 | P0 | Eliminate `removeChildView`/`addChildView` thrashing, redundant `setBounds`, & no-op chrome/sidebar IPC | `View.setVisible`, `getVisible`, `addChildView(v, 0)`, `getBounds` | `electron/main.ts`, `context-surface.ts`, `repair-surface.ts`, `split-drop-surface.ts` | `+22 / ~18 / -11` (net `+11`) | Instant tab switching without AppKit view teardown/re-parenting; stops overlay z-order churn on resize |
| 5 | P1 | Defer CDP `Network.enable`, drop unused `DOM`/`Accessibility.enable`, O(1) ring buffer | `webContents.debugger` | `../electron-playwright-mcp/src/electron/index.ts` | `+1 / ~3 / -4` (net `-3`) | Cuts per-tab CDP event serialization & eliminates 500-item array copy per response |
| 6 | P1 | Coalesce & equality-guard `BrowserLayout` `MutationObserver` | Complementary to `View.setBounds` | `src/layouts/BrowserLayout.tsx` | `+7 / ~2 / -0` (net `+7`) | Stops per-frame `querySelectorAll` + forced layout + `setChromeHeight` IPC storms during streaming |
| 7 | P1 | Restore `backgroundThrottling: true` default & drop `materializeView` override | `WebPreferences.backgroundThrottling`, `setBackgroundThrottling` | `electron/main.ts`, 3 overlay surfaces | `+0 / ~4 / -3` (net `-3`) | Stops hidden/detached views from forcing whole-window frame swaps & background CPU burn |
| 8 | P1 | Add `Cache-Control` headers & async `stat()` to packaged `serveRenderer()` | Node HTTP + Chromium HTTP/V8 code cache | `electron/main.ts` | `+4 / ~4 / -0` (net `+4`) | Eliminates main-thread sync disk stats and enables immutable bundle caching on reloads / `#quick` |
| 9 | P1 | Preconnect `REN_SERVER` on launch & add `https:`-only `browser:preconnect` IPC | `session.preconnect(options)` | `electron/main.ts` | `+10 / ~0 / -0` (net `+10`) | Overlaps DNS + TCP + TLS handshake with window boot / link hover (~100–300 ms saved) |
| 10 | P1 | Disable spellchecker on headless cloud browser & read-only overlays; pin non-macOS locale | `session.setSpellCheckerEnabled`, `setSpellCheckerLanguages`, `WebPreferences.spellcheck` | `electron/main.ts`, 3 read-only overlays | `+9 / ~0 / -0` (net `+9`) | Eliminates Hunspell `.bdic` CDN fetches & dictionary RAM on VPS cloud browser and read-only overlays |
| 11 | P2 | `v8CacheOptions: 'bypassHeatCheck'` on shell + Linux `ignore-gpu-blocklist` (flag audit) | `WebPreferences.v8CacheOptions`, `app.commandLine.appendSwitch` | `electron/main.ts` | `+2 / ~0 / -0` (net `+2`) | Compiles shell V8 code cache on first launch; enables GPU acceleration on blocklisted Linux drivers |
| 12 | P2 | Move agent cursor to `insertCSS` + isolated world `1001`; batch `tabs:get-context` | `webContents.insertCSS`, `executeJavaScriptInIsolatedWorld` | `electron/main.ts` | `+8 / ~26 / -16` (net `-8`) | Avoids CSP errors, repeated `<style>` injection, main-world pollution, and 2 extra IPC round-trips |
| 13 | P2 | Add `perf:snapshot` & env-gated `perf:trace` profiling helpers | `app.getAppMetrics`, `getOSProcessId`, `contentTracing` | `electron/main.ts` | `+19 / ~0 / -0` (net `+19`) | Per-tab RSS/CPU attribution and on-demand Chromium trace capture with zero idle cost |
| 14 | P2 | Add `browser:cache-stats` & `browser:clear-code-cache` hygiene IPC | `session.getCacheSize`, `session.clearCodeCaches` | `electron/main.ts` | `+9 / ~0 / -0` (net `+9`) | Enables bounded HTTP/V8 bytecode cache inspection and pruning without wiping cookies/storage |

---

## Detailed Recommendations

### 1. Lazy-install `electron-playwright-mcp` `onBeforeRequest` mock hook
- **Priority:** `P0`
- **Native API & Docs:** `WebRequest.onBeforeRequest(filter, listener)` (`electron.d.ts:18625,18636`), `WebRequestFilter` (`electron.d.ts:18711-18731`). Docs: `https://electronjs.org/docs/api/web-request`, `https://electronjs.org/docs/api/structures/web-request-filter`.
- **Current Gap:** `main.ts:137-143` starts `registerElectronPlaywrightMcp({ sessionPartition: 'persist:default' })`, which unconditionally calls `hookNetworkEvents(resolved)` at startup (`/Users/tims-stuff/electron-playwright-mcp/src/electron/index.ts:164,843-853`). That registers an **unfiltered** `onBeforeRequest` listener on `tabSession` even when `networkMocks` is empty — forcing every HTML, JS, CSS, image, font, XHR/fetch, beacon, and media-segment request across every web tab to stall in Chromium's Network Service, cross Mojo IPC to Node, run `networkMocks.find(...)`, and return `{}`.
- **Native Implementation (Direct as Written)** — `/Users/tims-stuff/electron-playwright-mcp/src/electron/index.ts`:
  ```ts
  // Delete line 164:
  //   hookNetworkEvents(resolved);

  // In POST /network/mock (after line 431, inside networkMocks.push({...});):
  hookNetworkEvents(config);

  // Replace lines 844 and 846:
  function hookNetworkEvents(config: RuntimeConfig): void {
    if (networkHooksInstalled || networkMocks.length === 0) return;
    networkHooksInstalled = true;
    runtimeSession(config).webRequest.onBeforeRequest({ urls: ["<all_urls>"] }, (details, callback) => {
  ```
- **Exact LOC Required:** `+1 / ~2 / -1` (**net `0`**). Cannot be shorter without either removing `POST /network/mock` functionality or leaving the startup Network Service IPC stall active.
- **Impact & Caveats:** Removes ~0.2–2 ms of main-process serialization per subresource request (tens to hundreds of milliseconds saved on heavy news/SaaS pages, and zero stalls when the main thread runs IPC/menu work). Because no `DELETE /network/mock` route exists today, the hook stays installed once a mock is registered during that process lifetime; if a clear route is later added, call `onBeforeRequest(null)` when `networkMocks.length === 0`.

---

### 2. Filter `defaultSession.webRequest` hooks to `types: ['subFrame']` and exclude localhost
- **Priority:** `P0`
- **Native API & Docs:** `WebRequest.onBeforeSendHeaders(filter, listener)` (`electron.d.ts:18644`), `WebRequest.onHeadersReceived(filter, listener)` (`electron.d.ts:18677`), `WebRequestFilter` (`electron.d.ts:18711-18731`). Docs: `https://electronjs.org/docs/api/web-request`, `https://electronjs.org/docs/api/structures/web-request-filter`.
- **Current Gap:** `electron/main.ts:1342-1392` registers both `onBeforeSendHeaders` and `onHeadersReceived` on `win.webContents.session` (`defaultSession`) with `{ urls: ['*://*/*'] }` and no `types` or `excludeUrls`. Every shell JS module, stylesheet, font, image, API fetch, SSE stream, and WebSocket crosses Chromium's Network Service → main-process Mojo IPC twice just to hit an early return on `details.resourceType !== 'subFrame'`. It also unnecessarily intercepts localhost sandbox iframes (`mcp-app-sandbox.ts`).
- **Native Implementation (Direct as Written)** — `electron/main.ts:1342-1376`:
  ```ts
  const SUBFRAME_FILTER: Electron.WebRequestFilter = {
    urls: ['*://*/*'],
    excludeUrls: ['http://localhost/*', 'http://127.0.0.1/*'],
    types: ['subFrame'],
  }
  win.webContents.session.webRequest.onBeforeSendHeaders(
    SUBFRAME_FILTER,
    (details, callback) => {
      const isYouTubeEmbed = details.url.startsWith('https://www.youtube.com/embed/') ||
        details.url.startsWith('https://www.youtube-nocookie.com/embed/')
      // (Delete redundant lines 1347-1350: `if (!isYouTubeEmbed && details.resourceType !== 'subFrame') { ... }`)
  ```
  ```ts
  win.webContents.session.webRequest.onHeadersReceived(
    SUBFRAME_FILTER,
    (details, callback) => {
      if (!details.responseHeaders) {
        callback({})
        return
      }
  ```
- **Exact LOC Required:** `+5 / ~4 / -4` (**net `+1`**). Cannot be shorter without dropping `excludeUrls` (which would keep intercepting localhost MCP App sandboxes) or leaving the dead `resourceType` checks.
- **Impact & Caveats:** Chromium evaluates `WebRequestFilter.types` and `excludeUrls` natively in C++ inside the Network Service before marshaling to JS, eliminating 2 IPC hops on every non-iframe shell request. Note Electron match patterns forbid port numbers inside `excludeUrls` — omitting the port (`http://localhost/*`, `http://127.0.0.1/*`) matches all ports (`:5173`, `:8765`, `:8935`). **Security note:** Stripping `X-Frame-Options` / `frame-ancestors` remains intentional for `EmbedTabs` and stays confined to `defaultSession`, never `tabSession`.

---

### 3. Hoist `tabSession.setCodeCachePath` to `app.whenReady()` and scope to the `persist:default` partition
- **Priority:** `P0`
- **Native API & Docs:** `session.setCodeCachePath(path)` (`electron.d.ts:12785`). Docs: `https://electronjs.org/docs/api/session`.
- **Current Gap:** `electron/main.ts:1401-1403` calls `tabSession.setCodeCachePath(join(app.getPath('userData'), 'code-cache'))` inside `createWindow()`. That creates two issues:
  1. `createWindow()` re-runs on every macOS Dock reopen (`activate` at `main.ts:1887-1889`), re-invoking `setCodeCachePath` instead of setting it once in `app.whenReady()` before any `session.fromPartition(SESSION_PARTITION)` call.
  2. It stores `persist:default`'s untrusted web-tab bytecode cache at top-level `<userData>/code-cache` instead of a partition-scoped directory (`<userData>/Partitions/default/code-cache`), diverging from Chromium's per-partition isolation layout (and risking cross-partition collisions if a second partition reuses the pattern). `defaultSession` stays on its native `<userData>/Code Cache` (`electron.d.ts:12778`), which already caches `http://localhost:5173`.
- **Native Implementation (Direct as Written)** — `electron/main.ts` (delete lines `1401-1403`, insert before `await openMainWindow()` at line `1868`):
  ```ts
  try {
    session.fromPartition(SESSION_PARTITION).setCodeCachePath(join(app.getPath('userData'), 'Partitions', 'default', 'code-cache'))
  } catch {}
  ```
- **Exact LOC Required:** `+3 / ~0 / -3` (**net `0`**). Cannot be shorter while keeping the `try/catch` guard required by `setCodeCachePath` and hoisting it to once-per-process startup.
- **Impact & Caveats:** Ensures the V8 bytecode cache directory is configured once before `createWindow()` and Dock-reopen calls, scoped cleanly to the `persist:default` partition directory. First-load JS parsing stays unchanged; repeat visits skip V8 parse/compile (~15–40% faster script evaluation on large SPAs). Note `setCodeCachePath` fails silently if the directory cannot be created (`electron.d.ts:12776-12777`). Existing `<userData>/code-cache` entries simply rebuild on next visit and can be removed manually if desired.

---

### 4. Eliminate `removeChildView`/`addChildView` thrashing, redundant `setBounds`, and no-op chrome/sidebar IPC
- **Priority:** `P0`
- **Native API & Docs:** `View.setVisible(visible)` (`electron.d.ts:15219`), `View.getVisible()` (`electron.d.ts:15179`), `View.addChildView(view, index?)` (`electron.d.ts:15170`), `View.getBounds()` (`electron.d.ts:15174`), `View.children` (`electron.d.ts:15224`). Docs: `https://electronjs.org/docs/api/view`, `https://electronjs.org/docs/api/web-contents-view`.
- **Current Gap:**
  1. `TabsManager.syncVisibleViews()` (`electron/main.ts:515-585`) removes hidden tabs with `contentView.removeChildView(existing.view)`, unconditionally calls `setBounds(...)` even when geometry is identical, unconditionally calls `raiseAllOverlays()` (`main.ts:584`), unconditionally calls `syncWindowMaterial()` (`main.ts:585`), and re-sends `browser:external-mode` (`main.ts:589`).
  2. `context-surface.ts:294-295`, `repair-surface.ts:135-136`, and `split-drop-surface.ts:316-317` all execute `removeChildView(view)` + `addChildView(view)` even when `view` is already topmost — tearing down and re-attaching native AppKit/Win32 subviews on every layout tick.
  3. `setChromeHeight` (`main.ts:2179-2184`) and `setSidebarWidth` (`main.ts:2187-2192`) trigger full `updateWebContentsViewBounds()` even when the reported pixel value is unchanged.
- **Native Implementation (Direct as Written)**:
  - `electron/main.ts` (delete `raiseAllOverlays()` at lines `195-199`, add `setBoundsIfChanged`, update `TabsManager`, and equality-guard `setChromeHeight`/`setSidebarWidth`):
  ```ts
  function setBoundsIfChanged(view: WebContentsView, next: Electron.Rectangle): void {
    const cur = view.getBounds()
    if (cur.x !== next.x || cur.y !== next.y || cur.width !== next.width || cur.height !== next.height) {
      view.setBounds(next)
    }
  }
  ```
  ```ts
  // On TabsManager (with lines 968-970 in reset() resetting both fields):
  private lastSplitMode: SplitState['mode'] = 'single'
  private lastExternalSingleMode: boolean | null = null

  // In isVisible() (line 460):
  return Boolean(t.view && t.view.getVisible() && mainWindow && !mainWindow.isDestroyed() && mainWindow.contentView.children.includes(t.view))

  // In syncVisibleViews():
  //   hidden loop (lines 519-523):
  if (!existing.view.webContents.getBackgroundThrottling()) existing.view.webContents.setBackgroundThrottling(true)
  if (existing.view.getVisible()) existing.view.setVisible(false)
  //   fullscreen / single / split attach (replace setBounds + addChildView blocks at 539-543, 552-556, 575-579):
  setBoundsIfChanged(view, targetBounds)
  if (!contentView.children.includes(view)) contentView.addChildView(view, 0)
  if (!view.getVisible()) view.setVisible(true)
  //   replace line 584-590:
  if (this.lastSplitMode !== this.splitState.mode) { this.lastSplitMode = this.splitState.mode; syncWindowMaterial() }
  if (this.lastExternalSingleMode !== externalSingleMode && !mainWindow.webContents.isDestroyed()) {
    this.lastExternalSingleMode = externalSingleMode
    mainWindow.webContents.send('browser:external-mode', externalSingleMode)
  }

  // In reset():
  this.lastSplitMode = 'single'
  this.lastExternalSingleMode = null

  // In setChromeHeight (line 2181) and setSidebarWidth (line 2189):
  const next = Number.isFinite(height) && height > 0 ? height : CHROME_HEIGHT
  if (next === chromeHeight) return { success: true }
  chromeHeight = next
  // (same 3-line pattern for sidebarWidth)
  ```
  - `electron/context-surface.ts` (`bringToTop` lines `294-295`, plus bounds guards on lines `337` and `352`):
  ```ts
  if (content.children[content.children.length - 1] !== view) content.addChildView(view)
  // Before widgetView.setBounds / discoveryView.setBounds:
  const wc = this.widgetView.getBounds()
  if (wc.x !== widgetResult.bounds.x || wc.y !== widgetResult.bounds.y || wc.width !== widgetResult.bounds.width || wc.height !== widgetResult.bounds.height) this.widgetView.setBounds(widgetResult.bounds)
  const dc = this.discoveryView.getBounds()
  if (dc.x !== discoveryResult.bounds.x || dc.y !== discoveryResult.bounds.y || dc.width !== discoveryResult.bounds.width || dc.height !== discoveryResult.bounds.height) this.discoveryView.setBounds(discoveryResult.bounds)
  ```
  - `electron/repair-surface.ts` (`raise()` lines `135-136`, `layout()` line `146`):
  ```ts
  if (content.children[content.children.length - 1] !== this.view) content.addChildView(this.view)
  // In layout():
  const next = { x: Math.max(area.x, area.x + area.width - width - SURFACE_MARGIN), y: Math.max(area.y, area.y + area.height - height - this.orbClearance), width, height }
  const cur = this.view.getBounds()
  if (cur.x !== next.x || cur.y !== next.y || cur.width !== next.width || cur.height !== next.height) this.view.setBounds(next)
  ```
  - `electron/split-drop-surface.ts` (`raise()` lines `316-317`):
  ```ts
  if (content.children[content.children.length - 1] !== this.view) content.addChildView(this.view)
  ```
- **Exact LOC Required:** `+22 / ~18 / -11` (**net `+11`** across 4 files: `main.ts` `+18 / ~12 / -8`, `context-surface.ts` `+2 / ~3 / -1`, `repair-surface.ts` `+2 / ~2 / -1`, `split-drop-surface.ts` `+0 / ~1 / -1`). Cannot be shorter without breaking Rule 6 (`isVisible()`), leaving `raiseAllOverlays()` as an unused symbol under `noUnusedLocals`, or leaving stale cached state across macOS window reopen.
- **Impact & Caveats:** Inserting tab views at index `0` (`addChildView(view, 0)`) keeps overlays permanently above tabs without re-parenting them; `electron.d.ts:15167-15169` guarantees calling `addChildView(view)` on an existing child reorders it to topmost without `removeChildView`. **macOS caveat:** Verify `view.setVisible(true)` after prolonged occlusion on macOS Electron 39.8.10 — older Electron issues (`#41276`, `#43293`, `#47351`, `#44590`, `#51718`) document blank frames (`HideDelegatedFrameHostMac`) or occlusion-state clashes when toggling `setVisible` on `WebContentsView`. If `#41276` reproduces on your target macOS build, revert *only* the hidden-tab `setVisible(false)` line to `removeChildView` while keeping `addChildView(view, 0)`, `setBoundsIfChanged`, `bringToTop` reordering, and `chromeHeight`/`sidebarWidth` equality guards (zero regression risk on all OSes).

---

### 5. Defer CDP `Network.enable`, drop unused `DOM`/`Accessibility.enable`, and fix O(N) array copy
- **Priority:** `P1`
- **Native API & Docs:** `webContents.debugger` (`electron.d.ts:17809`, `Debugger` docs at `electron.d.ts:7341`). Docs: `https://electronjs.org/docs/api/debugger`.
- **Current Gap:** Every automation call invokes `ensureCdp()` (`/Users/tims-stuff/electron-playwright-mcp/src/electron/index.ts:323,626,647-679`), permanently attaching CDP `1.3` and enabling `Page`, `DOM`, `Runtime`, `Accessibility`, and `Network` domains — even though the server only ever calls `Page.captureScreenshot`, `Runtime.evaluate`, and `Input.*` (verified across `index.ts:322-464`). Worse, `ensureCdpNetwork()` copies a 500-entry array via `[...networkEvents.slice(-499), {...}]` on *every* `Network.responseReceived` event.
- **Native Implementation (Direct as Written)** — `/Users/tims-stuff/electron-playwright-mcp/src/electron/index.ts`:
  ```ts
  // Inside GET /network/requests (line 421):
  if (ctx.req.method === "GET" && relative === "/network/requests") {
    await ensureCdpNetwork(webContents);
    return sendJson(ctx.res, networkEvents);
  }

  // Delete lines 653, 655, 656 from ensureCdp():
  //   DOM.enable, Accessibility.enable, ensureCdpNetwork(webContents)

  // Replace lines 667-668 & 673-674 inside ensureCdpNetwork():
  if (networkEvents.length >= 500) networkEvents.shift();
  networkEvents.push({
    url: String(response.url ?? ""),
    method: String(params.type ?? ""),
    status: typeof response.status === "number" ? response.status : undefined,
  });
  ```
- **Exact LOC Required:** `+1 / ~3 / -4` (**net `-3`**). Cannot be shorter while preserving lazy `/network/requests` capture and bounded 500-entry retention.
- **Impact & Caveats:** Eliminates continuous CDP DOM/a11y tree mirroring and network-event IPC serialization on tabs touched by Playwright/MCP until `/network/requests` is explicitly queried, and drops response logging from O(500) allocation to amortized O(1). **Caveat:** The first `GET /network/requests` call on a given tab only captures responses received *after* that call enables `Network`.

---

### 6. Coalesce and equality-guard `BrowserLayout.tsx`'s `MutationObserver`
- **Priority:** `P1`
- **Native API & Docs:** Complementary renderer guard for `View.setBounds` (`electron.d.ts:15218`). Docs: `https://electronjs.org/docs/api/view`.
- **Current Gap:** `src/layouts/BrowserLayout.tsx:184-220` observes the entire `document.body` (`childList`, `subtree`, `attributes: ['style', 'class', 'data-state', 'data-open', 'hidden']`) and schedules `requestAnimationFrame(report)` on every mutation — including Agent Panel streaming tokens, Framer Motion ticks, and hover transitions — causing forced synchronous layout (`getBoundingClientRect()` over every `[role="menu"]` / popper) and redundant `setChromeHeight` IPC every frame.
- **Native Implementation (Direct as Written)** — `src/layouts/BrowserLayout.tsx:188-219`:
  ```ts
    let lastBottom = -1
    let rafId = 0
    // Inside report(), replace line 202:
      if (bottom !== lastBottom) { lastBottom = bottom; void setChromeHeight(bottom) }
    // Replace line 207:
    const mutationObserver = new MutationObserver((records) => {
      if (rafId || records.every((r) => (r.target instanceof Element && r.target.closest('[data-agent-panel], .teaching-studio, [data-panel-overlay]')))) return
      rafId = requestAnimationFrame(() => { rafId = 0; report() })
    })
    // In cleanup (before line 219):
      if (rafId) cancelAnimationFrame(rafId)
  ```
- **Exact LOC Required:** `+7 / ~2 / -0` (**net `+7`**). Cannot be shorter without dropping panel-mutation filtering, rAF coalescing, or unmount cancellation.
- **Impact & Caveats:** Cuts forced layouts and `setChromeHeight` IPC to zero during Agent Panel streaming and sidebar animations, pairing directly with #4 on the main-process side.

---

### 7. Restore `backgroundThrottling: true` default and drop `materializeView` override
- **Priority:** `P1`
- **Native API & Docs:** `WebPreferences.backgroundThrottling` (`electron.d.ts:18381`), `webContents.setBackgroundThrottling(allowed)` (`electron.d.ts:17653`). Docs: `https://electronjs.org/docs/api/web-contents`, `https://electronjs.org/docs/api/structures/web-preferences`.
- **Current Gap:** `electron.d.ts:18376-18379` explicitly warns that when *any* `webContents` displayed in a `BrowserWindow` disables `backgroundThrottling`, frames are drawn and swapped for the whole window and its sibling views. Currently `ensureView()` (`main.ts:811`), `context-surface.ts:387`, `repair-surface.ts:167`, and `split-drop-surface.ts:399` all hardcode `backgroundThrottling: false`, and `materializeView()` (`main.ts:919-921`) unconditionally calls `setBackgroundThrottling(false)` even on unattached/background automation tabs.
- **Native Implementation (Direct as Written)**:
  - Change `backgroundThrottling: false` → `backgroundThrottling: true` at `electron/main.ts:811`, `electron/context-surface.ts:387`, `electron/repair-surface.ts:167`, and `electron/split-drop-surface.ts:399`.
  - Delete lines `919-921` in `electron/main.ts` (`materializeView()`).
- **Exact LOC Required:** `+0 / ~4 / -3` (**net `-3`**). Cannot be shorter while removing all 5 overrides.
- **Impact & Caveats:** `syncVisibleViews()` already disables throttling for actively displayed external tabs (`main.ts:537,550,573`), so foreground tab rendering/animations remain unthrottled while newly created background tabs, materialized hidden tabs, and detached overlays properly throttle timers/rAF and stop forcing whole-window frame swaps. Verify overlay transitions remain crisp while visible; Chromium only throttles hidden/occluded/backgrounded views.

---

### 8. Add `Cache-Control` headers and async `stat()` to packaged `serveRenderer()`
- **Priority:** `P1`
- **Native API & Docs:** Chromium HTTP cache + V8 Code Cache eligibility on `http://localhost:5173` (`electron.d.ts:12781`). Docs: `https://electronjs.org/docs/api/session`.
- **Current Gap:** Packaged `Ren.app` serves every asset from `electron/main.ts:1680-1691` using synchronous `existsSync()` + `statSync()` on the main-process event loop and emits **no `Cache-Control` header**, forcing disk re-reads and blocking main-process IPC whenever the shell reloads or `QuickAgent` (`#quick`) opens.
- **Native Implementation (Direct as Written)** — `electron/main.ts:4,1682-1690`:
  ```ts
  // Line 4: remove `statSync` from `node:fs` import; add:
  import { stat } from 'node:fs/promises'

  // Replace lines 1682, 1685, 1689:
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url ?? '/', 'http://localhost').pathname)
    const file = normalize(join(root, path === '/' ? 'index.html' : path))
    try {
      if (!file.startsWith(root + sep) || !(await stat(file)).isFile()) { response.writeHead(404).end(); return }
    } catch { response.writeHead(404).end(); return }
    const cacheControl = extname(file) === '.html' ? 'no-cache' : path.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'public, max-age=3600'
    response.writeHead(200, { 'Content-Type': RENDERER_TYPES[extname(file)] ?? 'application/octet-stream', 'Cache-Control': cacheControl })
  ```
- **Exact LOC Required:** `+4 / ~4 / -0` (**net `+4`**). Cannot be shorter without dropping HTML revalidation (`context-surface.html` / `repair-surface.html` are unhashed and must stay `no-cache` across app updates) or keeping synchronous `statSync`.
- **Impact & Caveats:** Removes main-thread disk I/O blocking during boot and allows Chromium's HTTP cache + `defaultSession` V8 code cache to serve hashed Vite chunks (`/assets/*`) instantaneously in reloads and `QuickAgent`. Keep `http://localhost:5173` (do not migrate to a custom protocol) to preserve `localStorage` origin continuity (`main.ts:1668`).

---

### 9. Preconnect `REN_SERVER` on launch and expose `https:`-only `browser:preconnect` IPC
- **Priority:** `P1`
- **Native API & Docs:** `session.preconnect(options: PreconnectOptions)` (`electron.d.ts:12713,22046-22055`); `session.resolveHost(host, options)` (`electron.d.ts:12744,22245-22269`) for DNS-only prefetch when needed. Docs: `https://electronjs.org/docs/api/session`.
- **Current Gap:** Ren never calls `session.preconnect()` or `session.resolveHost()`. Cold launches wait for React mount before paying DNS + TCP + TLS RTT to `REN_SERVER` (`main.ts:1722`), and link hovers / omnibox typing do not warm target web-tab origins on `tabSession`.
- **Native Implementation (Direct as Written)** — `electron/main.ts` (in `app.whenReady()` before `openMainWindow()` at line `1868`, and after `browser:navigate` at line `1982`):
  ```ts
  if (REN_SERVER.startsWith('https://')) {
    session.defaultSession.preconnect({ url: REN_SERVER, numSockets: 2 })
  }
  ```
  ```ts
  ipcMain.on('browser:preconnect', (event, rawUrl: unknown) => {
    if (!validateIpcSender(event.senderFrame) || typeof rawUrl !== 'string') return
    try {
      const { origin, protocol } = new URL(rawUrl)
      if (protocol === 'https:') session.fromPartition(SESSION_PARTITION).preconnect({ url: origin, numSockets: 1 })
    } catch {}
  })
  ```
- **Exact LOC Required:** `+10 / ~0 / -0` (**net `+10`**). Cannot be shorter without dropping sender validation or the `https:` protocol restriction.
- **Impact & Caveats:** Saves ~1–3 RTTs (~50–300 ms depending on VPS region/TLS) on first API call and hovered link navigation; `numSockets` is valid in `[1, 6]` (`electron.d.ts:22052`). Wire renderer link-hover / omnibox debounce to `ipcRenderer.send('browser:preconnect', url)` only for high-intent hovers (do not fan out `preconnect` to every link on a page — use `resolveHost` if DNS-only warming across multiple origins is ever wanted).

---

### 10. Disable spellchecker on headless cloud browser & read-only overlays; pin non-macOS locale
- **Priority:** `P1`
- **Native API & Docs:** `session.setSpellCheckerEnabled(enable)` (`electron.d.ts:12888`), `session.setSpellCheckerLanguages(languages)` (`electron.d.ts:12898`), `session.availableSpellCheckerLanguages` (`electron.d.ts:12946`), `WebPreferences.spellcheck` (`electron.d.ts:18560`). Docs: `https://electronjs.org/docs/api/session`.
- **Current Gap:** Every session and `WebContentsView` defaults to `spellcheck: true` (`electron.d.ts:18560`). The headless VPS cloud browser (`IS_CLOUD_BROWSER`, `main.ts:50`) has no human typist yet loads Hunspell `.bdic` dictionaries and spellchecks every automated `fill`/`type`. Likewise, 3 purely read-only overlay surfaces (`repair-surface.ts`, `split-drop-surface.ts`, `screen-access-surface.ts`) never contain text inputs. (`context-surface.ts` is intentionally **excluded** because `ContextTray.tsx` and `SendToIssue.tsx` host `<input>`/`<textarea>` elements; `defaultSession` keeps native spellcheck for issue/doc editors.)
- **Native Implementation (Direct as Written)**:
  - `electron/main.ts` (right after `tabSession` creation at line `1396`, or alongside hoisted `tabSession` setup in `app.whenReady()`):
  ```ts
  if (IS_CLOUD_BROWSER) tabSession.setSpellCheckerEnabled(false)
  else if (process.platform !== 'darwin') {
    const locale = app.getLocale()
    const lang = tabSession.availableSpellCheckerLanguages.includes(locale) ? locale : 'en-US'
    tabSession.setSpellCheckerLanguages([lang])
  }
  ```
  - Add `spellcheck: false,` in `webPreferences` of `electron/repair-surface.ts` (line `167`), `electron/split-drop-surface.ts` (line `400`), and `electron/screen-access-surface.ts` (line `125`).
- **Exact LOC Required:** `+9 / ~0 / -0` (**net `+9`**). Cannot be shorter without dropping the `availableSpellCheckerLanguages` fallback or leaving one of the 3 read-only surfaces with Hunspell active.
- **Impact & Caveats:** Eliminates Chromium CDN `.bdic` dictionary downloads and Hunspell RAM (~10–30 MB + input-thread overhead on Linux/Windows VPS). **Platform caveat:** `setSpellCheckerLanguages` and `setSpellCheckerDictionaryDownloadURL` are documented no-ops on macOS because macOS uses `NSSpellChecker` (`electron.d.ts:12881-12882,12895-12896`).

---

### 11. Enable `v8CacheOptions: 'bypassHeatCheck'` on shell + Linux `ignore-gpu-blocklist` (Chromium 142 Flag Audit)
- **Priority:** `P2`
- **Native API & Docs:** `WebPreferences.v8CacheOptions` (`electron.d.ts:18575`), `app.commandLine.appendSwitch(switch, value?)` (`electron.d.ts:6958`). Docs: `https://electronjs.org/docs/api/structures/web-preferences`, `https://electronjs.org/docs/api/command-line`.
- **Current Gap:** `mainWindow` (`main.ts:1257-1264`) uses default `v8CacheOptions: 'code'`, which waits for a second load heat-check before persisting V8 bytecode for the shell's large React bundle. On Linux desktop (`!DISABLE_GPU`), Chromium's conservative GPU blocklist can force software compositing.
- **Native Implementation (Direct as Written)** — `electron/main.ts` (after line `57`, and inside `mainWindow.webPreferences` at line `1264`):
  ```ts
  if (process.platform === 'linux' && !DISABLE_GPU) app.commandLine.appendSwitch('ignore-gpu-blocklist')
  ```
  ```ts
  v8CacheOptions: 'bypassHeatCheck',
  ```
- **Exact LOC Required:** `+2 / ~0 / -0` (**net `+2`**). Cannot be shorter.
- **Impact & Caveats:** Persists V8 code cache for the shell React bundle on first launch with lazy compilation (do **not** set `bypassHeatCheck` or `bypassHeatCheckAndEagerCompile` on `tabSession`, which would slow first navigation on arbitrary multi-MB sites). Test Linux `ignore-gpu-blocklist` against target drivers; fall back to `ELECTRON_DISABLE_GPU=1` on unstable GPUs.

#### Chromium 142 / Electron 39 Flag Audit (Do NOT Cargo-Cult)

| Flag / Feature | Status in Electron 39 / Chromium 142 | Recommendation |
|---|---|---|
| `enable-gpu-rasterization`, `enable-oop-rasterization`, `enable-zero-copy` | Enabled by default via Viz on desktop OSes | **Skip** (redundant; legacy flags deprecated/ignored) |
| `enable-quic` (HTTP/3) | Enabled by default in Chromium network stack (`Alt-Svc`) | **Skip** (already active) |
| `use-angle=metal` (macOS) | Default backend on modern macOS / Apple Silicon | **Skip** unless overriding a forced OpenGL setup |
| `enable-features=BackForwardCache` | Controlled by Electron's `ContentBrowserClient::IsBackForwardCacheSupported()` delegate | **Cannot force via flag alone** if delegate disables it; verify eligibility in DevTools rather than cargo-culting |
| `enable-features=CanvasOopRasterization` / `Vulkan` | Experimental on Linux/Windows; driver crash risk | **Skip** globally; opt-in only per validated GPU profile |
| `disable-features=CalculateNativeWinOcclusion` | Disables occlusion culling (raises GPU/battery usage) | **Do not use** |
| `disable-site-isolation-trials` | Breaks Spectre/site-isolation security boundary | **Do not use** |

---

### 12. Move agent cursor to `insertCSS` + isolated world `1001`; batch `tabs:get-context` into 1 IPC call
- **Priority:** `P2`
- **Native API & Docs:** `webContents.insertCSS(css, { cssOrigin: 'user' })` (`electron.d.ts:17388,20955-20961`), `webContents.executeJavaScriptInIsolatedWorld(worldId, scripts)` (`electron.d.ts:17247`). Docs: `https://electronjs.org/docs/api/web-contents`.
- **Current Gap:** `browser:set-agent-cursor` (`main.ts:2099-2130`) injects a `<style>` element and runs `matchMedia` + DOM queries in the **page's main JS world** every 450 ms (`AgentCursor.tsx:32`), and `clearAgentCursorFrom` (`main.ts:494`) + `browser:set-takeover` (`main.ts:2143`) also execute in the main world (CSP/page-JS collision risk). Separately, `tabs:get-context` (`main.ts:2313-2327`) fires **3 sequential `executeJavaScript` IPC round-trips** (`innerText`, `outerHTML`, `querySelectorAll('meta...')`) in the main world instead of 1 batched isolated-world call.
- **Native Implementation (Direct as Written)** — `electron/main.ts`:
  ```ts
  // Above browser:set-agent-cursor (line 2099):
  const cursorCssInjected = new WeakSet<Electron.WebContents>()
  const CURSOR_CSS = '@keyframes ron-cursor-breathe{0%,100%{opacity:.78}50%{opacity:1}}#ron-agent-cursor{position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;transition:transform 450ms cubic-bezier(0.16,1,0.3,1);animation:ron-cursor-breathe 5.5s ease-in-out infinite}@media(prefers-reduced-motion:reduce){#ron-agent-cursor{transition:none;animation:none}}'
  function ensureCursorCss(wc: Electron.WebContents): void {
    if (cursorCssInjected.has(wc)) return
    cursorCssInjected.add(wc)
    wc.once('did-navigate', () => cursorCssInjected.delete(wc))
    void wc.insertCSS(CURSOR_CSS, { cssOrigin: 'user' }).catch(() => cursorCssInjected.delete(wc))
  }

  // Replace lines 494-496 (clearAgentCursorFrom) and 2143-2145 (browser:set-takeover):
  void wc.executeJavaScriptInIsolatedWorld(1001, [{ code: 'document.getElementById("ron-agent-cursor")?.remove()' }]).catch(() => undefined)

  // Replace lines 2105-2129 in browser:set-agent-cursor (25 -> 14 lines):
  if (x != null && y != null) ensureCursorCss(view.webContents)
  const code = `(() => {
    const existing = document.getElementById('ron-agent-cursor');
    if (${x == null || y == null}) { existing?.remove(); return; }
    let node = existing;
    if (!node || !node.isConnected) {
      node?.remove();
      node = document.createElement('div');
      node.id = 'ron-agent-cursor';
      node.setAttribute('aria-hidden', 'true');
      node.innerHTML = ${JSON.stringify(CURSOR_SVG)};
      document.documentElement.append(node);
    }
    node.style.transform = ${JSON.stringify(x != null && y != null ? `translate(${x - CURSOR_TIP}px, ${y - CURSOR_TIP}px)` : '')};
  })()`
  void view.webContents.executeJavaScriptInIsolatedWorld(1001, [{ code }]).catch(() => undefined)

  // Replace lines 2313-2327 in tabs:get-context (15 -> 10 lines):
  let pageText = '', pageHtml = '', metas: Array<{ name: string; content: string }> = []
  try {
    const snap = await webContents.executeJavaScriptInIsolatedWorld(1001, [{
      code: `({ pageText: document.body?.innerText ?? "", pageHtml: document.documentElement?.outerHTML ?? "", metas: Array.from(document.querySelectorAll('meta[name], meta[property]')).map((n) => ({ name: n.getAttribute('name') || n.getAttribute('property') || '', content: n.getAttribute('content') || '' })).filter((e) => e.name && e.content) })`,
    }]) as { pageText?: string; pageHtml?: string; metas?: Array<{ name: string; content: string }> }
    pageText = snap?.pageText ?? ''
    pageHtml = snap?.pageHtml ?? ''
    metas = Array.isArray(snap?.metas) ? snap.metas : []
  } catch { /* Detached or restricted document. */ }
  ```
- **Exact LOC Required:** `+8 / ~26 / -16` (**net `-8`**). Cannot be shorter without dropping `did-navigate` CSS cache invalidation or error handling on detached frames.
- **Impact & Caveats:** `cssOrigin: 'user'` stylesheets bypass page `style-src` CSP, avoid mutating `<head>`/`<html>` style nodes, and remove per-step `matchMedia` evaluation; batching `tabs:get-context` cuts 3 serial IPC round-trips to 1 while isolating DOM reads from page monkey-patches. Caveat: `insertCSS` persists across SPA in-page navigations and resets automatically on full-document `did-navigate` (handled by `once('did-navigate', ...)`).

---

### 13. Add lightweight profiling IPC (`perf:snapshot` & env-gated `perf:trace`)
- **Priority:** `P2`
- **Native API & Docs:** `app.getAppMetrics()` (`electron.d.ts:1108`, `ProcessMetric` `10855-10903`, `CPUUsage` `7212-7229`, `MemoryInfo` `9245-9264`), `webContents.getOSProcessId()` (`electron.d.ts:17299`), `contentTracing.startRecording` / `stopRecording` (`electron.d.ts:7021,7038`, `TraceCategoriesAndOptions` `13963-13988`). Docs: `https://electronjs.org/docs/api/app`, `https://electronjs.org/docs/api/content-tracing`, `https://electronjs.org/docs/api/web-contents`.
- **Current Gap:** Ren has zero runtime telemetry mapping Electron renderer/GPU/Network Service processes back to `TabsManager` tabs or capturing on-demand Chromium performance traces for navigation and tab-switch regressions.
- **Native Implementation (Direct as Written)** — `electron/main.ts` (append to imports: `contentTracing`; append at end of file):
  ```ts
  ipcMain.handle('perf:snapshot', (event) => {
    if (!validateIpcSender(event.senderFrame)) return null
    const tabByPid = new Map<number, { id: string; url: string }>()
    for (const tab of tabsManager.list()) {
      const wc = tabsManager.view(tab.id)?.webContents
      if (wc && !wc.isDestroyed()) tabByPid.set(wc.getOSProcessId(), { id: tab.id, url: tab.url })
    }
    return app.getAppMetrics().map((m) => ({
      pid: m.pid, type: m.type, name: m.name ?? m.serviceName ?? '',
      cpuPercent: m.cpu.percentCPUUsage, workingSetKB: m.memory.workingSetSize,
      tab: tabByPid.get(m.pid) ?? null,
    }))
  })

  ipcMain.handle('perf:trace', async (event, action: 'start' | 'stop') => {
    if (!validateIpcSender(event.senderFrame) || process.env['RON_ENABLE_TRACING'] !== '1') return null
    if (action === 'start') {
      await contentTracing.startRecording({ categoryFilter: 'blink.user_timing,devtools.timeline,loading,navigation,netlog,electron', traceOptions: 'record-until-full' })
      return 'recording'
    }
    return contentTracing.stopRecording()
  })
  ```
- **Exact LOC Required:** `+19 / ~0 / -0` (**net `+19`**; add `contentTracing` to existing line-1 `electron` import). Cannot be shorter without dropping sender checks or the `RON_ENABLE_TRACING=1` guard protecting production builds from writing unbounded trace files to disk.
- **Impact & Caveats:** Zero idle overhead (invoked only on demand). Note `cpu.percentCPUUsage` returns `0` on the first sample (`electron.d.ts:7226`); call twice spaced ~1 s apart for live CPU deltas. `contentTracing.stopRecording()` writes a temp JSON trace openable in `ui.perfetto.dev` / DevTools Performance panel.

---

### 14. Add cache size inspection & V8 code-cache pruning (`getCacheSize`, `clearCodeCaches`)
- **Priority:** `P2`
- **Native API & Docs:** `session.getCacheSize()` (`electron.d.ts:12599`), `session.clearCodeCaches(options: ClearCodeCachesOptions)` (`electron.d.ts:12468,19683-19690`). Docs: `https://electronjs.org/docs/api/session`.
- **Current Gap:** Ren persists `tabSession` HTTP cache and V8 bytecode cache indefinitely with no API to measure cache growth or clear stale code caches without wiping cookies, logins, and IndexedDB. (Note: `webContents.stopFindInPage('clearSelection')` at `electron.d.ts:17772` is **not** wired yet because Ren has zero `findInPage` callers in `src/` — add it in `switch()` / `navigateTab()` / `close()` once Find-in-Page ships, rather than introducing dead code now. Similarly, `webContents.navigationHistory.restore()` at `electron.d.ts:9958` applies only if Ren later adds disk-persisted tab session restore.)
- **Native Implementation (Direct as Written)** — `electron/main.ts` (append at end of file):
  ```ts
  ipcMain.handle('browser:cache-stats', async (event) => {
    if (!validateIpcSender(event.senderFrame)) return null
    return { httpCacheBytes: await session.fromPartition(SESSION_PARTITION).getCacheSize() }
  })
  ipcMain.handle('browser:clear-code-cache', async (event) => {
    if (!validateIpcSender(event.senderFrame)) return false
    await session.fromPartition(SESSION_PARTITION).clearCodeCaches({ urls: [] })
    return true
  })
  ```
- **Exact LOC Required:** `+9 / ~0 / -0` (**net `+9`**). Cannot be shorter without omitting `validateIpcSender`.
- **Impact & Caveats:** Enables a Settings "Trim browser cache" control or startup threshold check (e.g., pruning V8 bytecode cache after major Electron upgrades without touching logins or HTTP assets). Passing `{ urls: [] }` removes all entries in the session's code-cache directory (`electron.d.ts:19686-19687`); pair with `clearCache()` only when the user explicitly clears HTTP cache.

---

## Total LOC Rollup

| Tier | Items Included | Added (`+`) | Modified (`~`) | Deleted (`-`) | Net LOC |
|---|---|---:|---:|---:|---:|
| **P0 only** | #1 – #4 | `+31` | `~24` | `-19` | **`+12`** |
| **P0 + P1** | #1 – #10 | `+62` | `~37` | `-26` | **`+36`** |
| **All items (P0 + P1 + P2)** | #1 – #14 | `+100` | `~63` | `-42` | **`+58`** |

*Note: Items #1 and #5 live in sibling package `/Users/tims-stuff/electron-playwright-mcp/src/electron/index.ts`; all other edits live in `RenBrowserRebuild` (`electron/` + `src/layouts/BrowserLayout.tsx`). Zero source files were modified during this audit.*
