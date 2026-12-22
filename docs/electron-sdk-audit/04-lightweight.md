# Electron 39.8.10 Lightweight Audit: RAM, Process Count, Disk Footprint & Bundle Size

**Scope:** Runtime memory reclamation, resident `WebContentsView` / `BrowserWindow` lifecycle, `Session` / partition consolidation, Chromium/V8 flags, `NativeImage` / IPC buffer retention, ASAR & `electron-builder` packaging, headless VPS footprint, and renderer bundle splitting.  
**Target Electron Version:** `39.8.10` (verified in `/Users/tims-stuff/.gemini/antigravity/worktrees/ren-v5/node_modules/electron/package.json:3`; `package.json:173` declares `"^39.2.7"`).  
**Primary Type Definitions:** `/Users/tims-stuff/.gemini/antigravity/worktrees/ren-v5/node_modules/electron/electron.d.ts` (25,858 lines).  
**Codebase Audited (read-only):** `ren-vps-native-fixes` (`electron/*.ts`, `electron.vite.config.ts`, `electron-builder.config.js`, `package.json`, `deploy/`, `src/main.tsx`, `src/App.tsx`, `src/context-surface.tsx`, `src/repair-surface.tsx`, `src/lib/panel-stream.ts`, `dist/`).

---

## Current Baseline

### Resident Processes, Windows, Views & Sessions

| Component | Type | File:Line | Idle Lifetime | Session Partition | `backgroundThrottling` | Bundle Loaded |
|---|---|---|---|---|---|---|
| `mainWindow` | `BrowserWindow` | `electron/main.ts:1239` | Always alive | `defaultSession` | default (`true`) | `index.html` (`12 MB` JS + `1.5 MB` `panel-stream` + `617 KB` `InterestsWidget` + `526 KB` CSS) |
| `contextSurface.widgetView` | `WebContentsView` | `electron/context-surface.ts:67,235,379` | Always alive while `isShellMounted()` (even collapsed to 56 px orb) | `ron-context-surface` (in-memory) | `false` (`:387`) | `context-surface.html` (`1.5 MB` `panel-stream` + `617 KB` `InterestsWidget` + `526 KB` CSS) |
| `contextSurface.discoveryView` | `WebContentsView` | `electron/context-surface.ts:68,239,245` | Alive forever after first open (`detachDiscoveryView(false)`) | `ron-context-surface` (in-memory) | `false` (`:387`) | `context-surface.html?surface=discovery` |
| `repairSurface.view` | `WebContentsView` | `electron/repair-surface.ts:62,98,121,159` | Alive forever after first repair (`detach()` defaults `destroy = false`) | `ron-repair-surface` (in-memory) | `false` (`:167`) | `repair-surface.html` (`1.5 MB` `panel-stream` + `526 KB` CSS + `RepairPanel`) |
| `splitDropSurface.view` | `WebContentsView` | `electron/split-drop-surface.ts:289,302,392` | Alive forever after first split drag (`detach(false)`) | `ron-split-drop-surface` (in-memory) | `false` (`:399`) | inline `data:text/html` |
| `quickAgentWindow` | `BrowserWindow` | `electron/main.ts:1488,1515,1539` | Alive forever after first `Alt+Space` (`win.hide()` on blur) | `defaultSession` | default (`true`) | `index.html#quick` (full **12 MB** main bundle) |
| `screenAccessSurface.win` | `BrowserWindow` | `electron/screen-access-surface.ts:67,103,150` | Destroyed on close (`win.close()`), macOS only | `ren-screen-access` (in-memory) | default (`true`) | inline `data:text/html` |
| External tabs | `WebContentsView[]` | `electron/main.ts:415-992,805` | Unbounded; never discarded | `persist:default` | `false` (`:811`, `:920`) | arbitrary sites |

- **Idle non-tab renderer count** (after exercising each UI feature once, 0 external tabs): **up to 6 live Chromium renderers** (`mainWindow`, `widgetView`, `discoveryView`, `repairSurface`, `splitDropSurface`, `quickAgentWindow`) **+ 1 Chromium spare renderer** (`SpareRendererForSitePerProcess` enabled by default).
- **Distinct `Session` instances**: **6** (`defaultSession`, `persist:default`, `ron-context-surface`, `ron-repair-surface`, `ron-split-drop-surface`, `ren-screen-access`), all 4 overlay/helper sessions defaulting to `cache: true`.

### Measured Disk & Bundle Footprint

| Artifact | Measured Size | Notes |
|---|---|---|
| `Electron.app` (`39.8.10`, darwin-arm64) | `255 MB` | Includes **220 `.lproj` dirs = `45.8 MB`** (`45,816 KB`); `en.lproj` alone is `524 KB` (`45.3 MB` / `44.2 MB` removable). `libvk_swiftshader.dylib` `16 MB`, `icudtl.dat` `10 MB`, `libGLESv2.dylib` `6.8 MB`, `resources.pak` `6.0 MB`, `libffmpeg.dylib` `2.1 MB`. |
| `node_modules` (`ren-v5`) | `1.4 GB` | `package.json` puts **149 packages in `dependencies`** (`148` renderer-only = **`429 MB` direct** excl. transitives), `13` in `devDependencies`, `1` in `optionalDependencies` (`electron-liquid-glass`, **0 imports**). |
| `dist/renderer/` | `57 MB` | `assets/`: **669 files / `54.9 MB`** (`553` `.js` = `51.5 MB`, `4` `.css` = `972 KB`, `62` `.woff2` + `50` `.woff`/`.ttf` = `2.4 MB`, `0` `.map` files). Largest chunks: `engine-CYjfH2As.js` (`15 MB`, Univer), `index-YcSn7xy0.js` (`12 MB`), `panel-stream-BPZ_HFfy.js` (`1.5 MB`, contains `react-dom` + `lucide` + `supabase` [543 refs] + `zustand` + `marked`). |
| `public/` | `7.1 MB` | **16 of 19 files have 0 references** across `src/`, `electron/`, `*.html`, `electron-builder.config.js` = **`3,360 KB` (`3.28 MB`)** dead assets copied into `dist/renderer/`. |
| `dist/electron/` | `188 KB` | `index.js` (`163 KB`) requires only `electron`, `electron-playwright-mcp` (0 runtime deps), and Node built-ins. |

### Already Properly Implemented (Excluded from Recommendations)

- **Tab code cache:** `tabSession.setCodeCachePath(join(app.getPath('userData'), 'code-cache'))` (`electron/main.ts:1402`).
- **Hidden tab throttling after sync & internal-route close:** `TabsManager.syncVisibleViews()` detaches non-visible tabs and calls `setBackgroundThrottling(true)` (`electron/main.ts:518-523`); navigating a tab back to `ron://` calls `tab.view.webContents.close()` (`electron/main.ts:749-752`).
- **`ScreenAccessSurface` teardown:** calls `win.close()` and clears `this.watch` `setInterval` (`electron/screen-access-surface.ts:136-150`).
- **Stray `BrowserWindow` cleanup:** `app.on('browser-window-created')` adopts and calls `win.destroy()` (`electron/main.ts:1221`).
- **GPU-off flags & sandbox:** `DISABLE_GPU` / `IS_CLOUD_BROWSER` disables hardware acceleration/compositing (`electron/main.ts:50-57`); `chrome-sandbox` remains root `4755` (`deploy/vps-install.sh:48-52`) — keep enabled (never recommend `--no-sandbox`).
- **Listener cleanup & JPEG helper:** `screenShare` listeners removed in `finally` (`electron/main.ts:1639-1643`); `voiceConversations` listeners removed on `destroyed`/`render-process-gone` (`electron/main.ts:2009-2016`); `jpegDataUrl` supports `maxEdge` + `quality` (`electron/main.ts:2405-2423`).
- **Zero renderer sourcemaps** (`0` `.map` files in `dist/renderer/`).
- **Native macOS vibrancy:** `electron/window-material.ts:64` uses built-in `win.setVibrancy('fullscreen-ui')` instead of `electron-liquid-glass`.

---

## Executive Summary Table

Ordered by Priority (`P0` → `P1` → `P2`), then Impact / LOC ratio.

| # | Priority | Feature | Native Electron 39 / Build API | Target File(s) | Exact LOC | Expected Impact |
|---|---|---|---|---|---|---|
| 1 | P0 | Enable `RON_CLOUD_BROWSER=1` & CLI `--renderer-process-limit` on VPS | Chromium CLI `--renderer-process-limit`, existing `RON_CLOUD_BROWSER` gate | `deploy/systemd/ron-browser.service` | +1 / ~1 / -0 (net +1) | ~250–450 MB VPS RAM + eliminates GPU/compositor & 12 MB shell boot in `xvfb-run` |
| 2 | P0 | Destroy hidden overlay `WebContentsView`s (`repair`, `discovery`, idle `splitDrop`) | `WebContents.close()`, `View.removeChildView()` | `electron/repair-surface.ts`, `electron/context-surface.ts`, `electron/split-drop-surface.ts` | +4 / ~3 / -0 (net +4) | Drops up to **3 idle renderer processes** (~120–300 MB RAM) |
| 3 | P0 | Enable `asar: true`, `electronLanguages: ['en-US']`, drop duplicate icon | `electron-builder` `asar`, `asarUnpack`, `electronLanguages` | `electron-builder.config.js` | +2 / ~2 / -0 (net +2) | **−44.2 MB** locales (`220` → `1` `.lproj`), **−196 KB** dup icon, faster load & signing |
| 4 | P0 | Default `backgroundThrottling: true` on created/materialized tabs | `WebPreferences.backgroundThrottling`, `WebContents.setBackgroundThrottling()` | `electron/main.ts` | +0 / ~1 / -3 (net −3) | Stops background/automation-materialized tabs burning CPU & timers while detached |
| 5 | P0 | Memory-pressure tab discarding preserving URL, title, favicon & history | `app.getAppMetrics()`, `process.getSystemMemoryInfo()`, `navigationHistory.getAllEntries()`/`restore()`, `isCurrentlyAudible()`, `getOSProcessId()`, `close()` | `electron/main.ts` | +47 / ~0 / -0 (net +47) | Reclaims **~80–400 MB per idle external tab** with lossless back/forward stack |
| 6 | P0 | Move 148 renderer-only `dependencies` to `devDependencies`; drop unused `electron-liquid-glass` | `package.json` dependency graph (`electron-builder` omits `devDependencies`) | `package.json`, `electron.vite.config.ts` | +0 / ~149 / -3 (net −3)* | **−429 MB direct** (**~1 GB+** w/ transitives) removed from `Ren.app/Contents/Resources/app/node_modules/` |
| 7 | P1 | Disable Chromium `SpareRendererForSitePerProcess` & cap VPS V8 heap | `app.commandLine.appendSwitch('disable-features' \| 'js-flags', ...)` | `electron/main.ts` | +4 / ~0 / -0 (net +4) | **−1 idle renderer process** (~30–60 MB RAM); bounds VPS renderer V8 heap to 512 MB |
| 8 | P1 | Consolidate 4 isolated overlay `Session`s into 1 `{ cache: false }` partition | `session.fromPartition(partition, { cache: false })` | `electron/overlay-session.ts` + 4 surfaces | +11 / ~8 / -12 (net −1) | **6 → 3 `Session` / `NetworkContext` instances**; disables redundant in-memory HTTP caches |
| 9 | P1 | Idle-destroy `quickAgentWindow` & split `quick-agent.html` off 12 MB bundle | `BrowserWindow.destroy()`, `BrowserWindow.isVisible()`, `electron-vite` `input` | `electron/main.ts`, `electron.vite.config.ts`, `quick-agent.html`, `src/quick-agent.tsx`, `src/main.tsx` | +28 / ~5 / -5 (net +23) | Drops **1 permanent renderer** (~150–300 MB) after 60 s idle; cuts cold-open JS parse from 12 MB |
| 10 | P1 | Extract `plainText` & split `vendor-react`/`vendor-supabase` out of `panel-stream` | Vite/Rollup `build.rollupOptions.output.manualChunks` | `src/lib/plain-text.ts`, `src/lib/panel-stream.ts`, `src/components/agent-panel/RepairPanel.tsx`, `electron.vite.config.ts` | +19 / ~2 / -11 (net +8) | Removes Supabase & `panel-stream` (**1.5 MB** chunk) from `repair-surface.html` preload |
| 11 | P1 | Resize `screen-share` backdrop, JPEG thumbnails & release `ScreenAccessSurface.icon` | `WebContents.capturePage()`, `NativeImage.resize()`, `toJPEG()`, `desktopCapturer.getSources()` | `electron/main.ts`, `electron/screen-access-surface.ts` | +4 / ~4 / -0 (net +4) | **~4–8× smaller** IPC/base64 payloads on screen-share picker; frees cached icon bitmap on close |
| 12 | P2 | Lazy-start MCP App sandbox server & disable `spellcheck` on non-editable overlays | `WebPreferences.spellcheck`, existing `ensureMcpAppSandbox()` | `electron/main.ts`, `electron/repair-surface.ts`, `electron/split-drop-surface.ts`, `electron/screen-access-surface.ts`, `electron/context-surface.ts` | +4 / ~0 / -1 (net +3) | Eliminates idle `:8935` HTTP server until needed; skips Hunspell dictionaries on 4 non-editable views |
| 13 | P2 | `Cache-Control` + `defaultSession.setCodeCachePath` & prune 16 unused `public/` files | `Session.setCodeCachePath()`, HTTP `Cache-Control` | `electron/main.ts`, `public/` (16 files) | +6 / ~1 / -0 (net +6)† | **−3.28 MB** (`3,360 KB`) disk; enables V8 bytecode cache for packaged shell & faster reloads |
| 14 | P2 | Lazy-load `SignInPage`, `OnboardingPage`, `AIElementsShowcase` | `React.lazy()` (existing `RouteShell` `<Suspense>`) | `src/App.tsx` | +0 / ~4 / -0 (net 0) | Splits 3 non-shell routes out of the **12 MB** eager `index-YcSn7xy0.js` startup parse |

*\*148 lines in Item 6 are JSON key relocations from `dependencies` to `devDependencies` (not new code).*  
*†Plus deletion of 16 unreferenced static files in `public/` (`3,360 KB`).*

---

## Detailed Recommendations

### 1. Enable `RON_CLOUD_BROWSER=1` & CLI `--renderer-process-limit` on VPS (`P0`)

- **Native API & Docs Reference:** Chromium `--renderer-process-limit` switch (must be passed on CLI before Electron initializes Chromium; `app.commandLine.appendSwitch` inside JS frequently fails to apply); docs: `https://electronjs.org/docs/api/command-line` (`electron.d.ts:6939`). Reuses existing `IS_CLOUD_BROWSER` gate (`electron/main.ts:50-57,1476`).
- **Current Gap in Ren:** Neither `deploy/systemd/ron-browser.service:16-21`, `deploy/ron.env.example:82-87`, nor `deploy/vps-bootstrap.sh:75-95` sets `RON_CLOUD_BROWSER=1`. Unless set manually in `/etc/ronbrowser/ron.env`, the headless VPS runs with GPU/compositing enabled, loads the full `12 MB` `index.html`, spawns `ContextSurface` (`widgetView`), registers `Alt+Space`, and allocates an unbounded number of Chromium renderer processes.
- **Native Implementation (Direct as Written):**
  ```ini
  # deploy/systemd/ron-browser.service (lines 18-21)
  Environment=RON_CLOUD_BROWSER=1
  ExecStart=/usr/bin/xvfb-run -a -s "-screen 0 1600x1000x24" /opt/ron/RonBrowserRebuild/node_modules/.bin/electron --renderer-process-limit=4 /opt/ron/RonBrowserRebuild
  ```
- **Exact LOC Required:** **+1 added / ~1 modified / -0 deleted (net +1, 2 touched).** One env line activates all existing headless guards in `main.ts`, and the CLI flag is required because Chromium parses `--renderer-process-limit` before JS executes.
- **Impact & Tradeoffs / Caveats:** Saves **~250–450 MB RAM** on idle VPS boot (skips `12 MB` React shell, `ContextSurface` renderer, and GPU/SwiftShader compositor) and caps tab renderer fan-out at 4 processes. **Security:** `chrome-sandbox` remains root `4755` (`deploy/vps-install.sh:48-52`); do **not** add `--no-sandbox`. If deployed in Docker with small `/dev/shm` (64 MB default), append `--disable-dev-shm-usage` on `ExecStart` as well.

---

### 2. Destroy Hidden Overlay `WebContentsView`s (`P0`)

- **Native API & Docs Reference:** `WebContents.close(opts?: CloseOpts): void` (`electron.d.ts:17190`, `https://electronjs.org/docs/api/web-contents`), `View.removeChildView` (`electron.d.ts:15151`, `https://electronjs.org/docs/api/view`).
- **Current Gap in Ren:**
  - `electron/repair-surface.ts:98,121` calls `this.detach()` (default `destroy = false` at `:211`), retaining its renderer process (`backgroundThrottling: false` at `:167`, `1.5 MB` `panel-stream` + `526 KB` CSS) forever after a single repair.
  - `electron/context-surface.ts:245` calls `this.detachDiscoveryView(false)`, retaining a 2nd `context-surface.html` renderer process forever after closing Discovery.
  - `electron/split-drop-surface.ts:302` calls `this.detach(false)`, retaining a drag-HUD renderer forever after the first tab drag.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/repair-surface.ts (:98 and :121)
  this.detach(true) // line 98 (inside update)
  this.detach(true) // line 121 (inside setShellMounted)

  // electron/context-surface.ts (:245)
  this.detachDiscoveryView(true)

  // electron/split-drop-surface.ts (:291, :300-303, :446)
  private idleTimer: NodeJS.Timeout | null = null
  // inside preview(zone):
  if (this.idleTimer) { clearTimeout(this.idleTimer); this.idleTimer = null }
  if (!zone) {
    this.detach(false)
    this.idleTimer = setTimeout(() => { this.idleTimer = null; this.detach(true) }, 10_000)
    return
  }
  // inside detach(destroy):
  if (destroy && this.idleTimer) { clearTimeout(this.idleTimer); this.idleTimer = null }
  ```
- **Exact LOC Required:** **+4 added / ~3 modified / -0 deleted (net +4, 7 touched).** `RepairSurface` and `discoveryView` hold all authoritative state in main/shell so instant destruction is lossless; `SplitDropSurface` needs the 10 s idle TTL + clear guard to avoid cold-spawning on consecutive drags within one gesture.
- **Impact & Tradeoffs / Caveats:** Eliminates up to **3 idle Chromium renderer processes** (**~120–300 MB RAM**). Re-opening `RepairSurface` or `discoveryView` incurs ~80–200 ms cold load (imperceptible for infrequent panels; mitigated further by Item #10). *Deeper option for `widgetView`:* `ContextSurface.widgetView` still stays resident even when collapsed to a 56 px orb (`electron/context-surface.ts:235`); lazily creating `widgetView` only when an external tab is displayed (rendering the collapsed orb inside the shell DOM on `ron://` routes) eliminates another ~80–150 MB renderer on internal pages.

---

### 3. Enable `asar: true`, `electronLanguages: ['en-US']` & Drop Duplicate Icon (`P0`)

- **Native API & Docs Reference:** `electron-builder` v26 `Configuration.asar` / `asarUnpack` / `electronLanguages` (verified in `ren-v5/node_modules/app-builder-lib/out/electron/ElectronFramework.js:60-101` and `https://www.electron.build/app-builder-lib.interface.platformspecificbuildoptions`).
- **Current Gap in Ren:** `electron-builder.config.js:27-28` sets `asar: false`, omits `electronLanguages` (shipping all **220 `.lproj` dirs = `45.8 MB`**, whereas `en.lproj` is `524 KB`), and duplicates `public/ren-app-icon.png` (`196 KB`) even though Vite already copies it to `dist/renderer/ren-app-icon.png` (checked by `electron/main.ts:1825`).
- **Native Implementation (Direct as Written):**
  ```js
  // electron-builder.config.js (lines 27-29)
  files: ['dist/electron/**', 'dist/renderer/**'],
  asar: true,
  asarUnpack: ['**/*.node'],
  electronLanguages: ['en-US'],
  ```
- **Exact LOC Required:** **+2 added / ~2 modified / -0 deleted (net +2, 4 touched).** `asarUnpack: ['**/*.node']` guarantees any native N-API binary loads outside the archive; `en-US` is required because `ElectronFramework.js:82-88` matches `en.lproj` on macOS via `startsWith('en-')` AND `en-US.pak` on Linux/Windows via exact match, while stripping `en_GB.lproj` / `en_FEMININE.lproj` and 217 other locales.
- **Impact & Tradeoffs / Caveats:** **−44.2 MB** (`45,292 KB`) of locale bundles on macOS (similarly cuts unused `.pak` files on Linux/Windows), **−196 KB** duplicate PNG, fewer open file descriptors / faster `stat` and code-signing. Note: `asar: true` preserves `app.getAppPath()` reads (`main.ts:1729` `readFileSync(join(app.getAppPath(), 'package.json'))`) transparently through Electron's patched `fs`. If Ren later ships non-English UI locales, add those BCP-47 tags to `electronLanguages`.

---

### 4. Default `backgroundThrottling: true` on Created & Materialized Tabs (`P0`)

- **Native API & Docs Reference:** `WebPreferences.backgroundThrottling?: boolean` (`electron.d.ts:18381`), `WebContents.setBackgroundThrottling(allowed: boolean): void` (`electron.d.ts:17653`, `https://electronjs.org/docs/api/web-contents`).
- **Current Gap in Ren:** `TabsManager.ensureView` (`electron/main.ts:811`) sets `backgroundThrottling: false`. Calling `tabs:create` (`electron/main.ts:2242`) for a background tab runs `ensureView()` + `loadURL()` without calling `syncVisibleViews()`, leaving that background tab permanently unthrottled until a tab switch. Likewise, `TabsManager.materializeView` (`electron/main.ts:919-921`) unconditionally calls `setBackgroundThrottling(false)` even when the materialized tab is not displayed.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:811 (inside ensureView webPreferences)
  backgroundThrottling: true

  // electron/main.ts:919-921 (delete these 3 lines from materializeView)
  // (syncVisibleViews already calls setBackgroundThrottling(false) for visible tabs at :537, :550, :573)
  ```
- **Exact LOC Required:** **+0 added / ~1 modified / -3 deleted (net −3, 4 touched).** Changing only one of the two sites leaves the other leaking unthrottled timers on detached tabs.
- **Impact & Tradeoffs / Caveats:** Restores Chromium's 1 Hz timer clamping, `requestAnimationFrame` suspension, and Page Visibility `hidden` state on background/detached tabs — cutting idle CPU and memory churn substantially with zero visible effect because `syncVisibleViews()` (`:537,550,573`) already unthrottles every attached tab. Caveat: MCP Playwright actions targeting a hidden background tab still work, though heavy animations/RAF loops inside that hidden tab will pause while detached.

---

### 5. Memory-Pressure Tab Discarding Preserving Metadata & `navigationHistory` (`P0`)

- **Native API & Docs Reference:**
  - `app.getAppMetrics(): ProcessMetric[]` (`electron.d.ts:1108`, `ProcessMetric` `:10855`, `MemoryInfo.workingSetSize` `:9263` in **KB**, `https://electronjs.org/docs/api/app`, `https://electronjs.org/docs/api/structures/memory-info`)
  - `process.getSystemMemoryInfo(): Electron.SystemMemoryInfo` (`electron.d.ts:25717`, KB, `https://electronjs.org/docs/api/process`)
  - `WebContents.navigationHistory.getAllEntries()` (`:9917`), `getActiveIndex()` (`:9913`), `restore({ entries, index })` (`:9958`, `RestoreOptions` `:22295`, `https://electronjs.org/docs/api/navigation-history`)
  - `WebContents.isCurrentlyAudible()` (`:17432`), `getOSProcessId()` (`:17299`), `close()` (`:17190`)
- **Current Gap in Ren:** `TabsManager` (`electron/main.ts:415-992`) never discards inactive external tabs. Every opened tab retains a full Chromium renderer process until explicitly closed or navigated to `ron://`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts — TabRecord (+2)
  lastActiveAt: number
  savedHistory?: { entries: Electron.NavigationEntry[]; index: number } | undefined

  // Module constants (+3)
  const TAB_DISCARD_IDLE_MS = 10 * 60_000
  const TAB_MEMORY_HIGH_KB = 350 * 1024
  const SYSTEM_FREE_RATIO_LOW = 0.15

  // TabsManager field (+1) + monitor (+5)
  private discardTimer: NodeJS.Timeout | null = null
  startMemoryMonitor(): void {
    if (this.discardTimer) return
    this.discardTimer = setInterval(() => this.reclaimIdleTabs(), 60_000)
    this.discardTimer.unref?.()
  }

  // Inside create() (+1): lastActiveAt: Date.now(),
  // Inside switch() (+1): tab.lastActiveAt = Date.now()
  // Inside navigateTab() (+1): tab.lastActiveAt = Date.now(); tab.savedHistory = undefined
  // Inside reset() (+1): if (this.discardTimer) { clearInterval(this.discardTimer); this.discardTimer = null }
  // Inside app.whenReady() (+1): tabsManager.startMemoryMonitor()

  // TabsManager methods (+28)
  private discardTab(tab: TabRecord): void {
    const wc = tab.view?.webContents
    if (!wc || wc.isDestroyed() || wc.isCurrentlyAudible() || wc.isLoading() || wc.isWaitingForResponse()) return
    const entries = wc.navigationHistory.getAllEntries()
    tab.savedHistory = entries.length > 0 ? { entries, index: wc.navigationHistory.getActiveIndex() } : undefined
    if (mainWindow && !mainWindow.isDestroyed() && mainWindow.contentView.children.includes(tab.view!)) {
      mainWindow.contentView.removeChildView(tab.view!)
    }
    wc.close()
    tab.view = undefined
  }
  private reclaimIdleTabs(): void {
    const sys = process.getSystemMemoryInfo()
    const lowFree = sys.total > 0 && sys.free / sys.total < SYSTEM_FREE_RATIO_LOW
    const rssByPid = new Map(app.getAppMetrics().map((m) => [m.pid, m.memory.workingSetSize]))
    const now = Date.now()
    for (const tab of this.tabs.values()) {
      if (!tab.isExternal || !tab.view || this.isTabDisplayed(tab.id)) continue
      const wc = tab.view.webContents
      if (wc.isDestroyed()) continue
      const idle = now - tab.lastActiveAt >= TAB_DISCARD_IDLE_MS
      const rss = rssByPid.get(wc.getOSProcessId()) ?? 0
      if (idle && (lowFree || rss >= TAB_MEMORY_HIGH_KB)) this.discardTab(tab)
    }
  }
  private restoreIfDiscarded(tab: TabRecord): void {
    if (!tab.savedHistory || !tab.view || tab.view.webContents.isDestroyed()) return
    const { entries, index } = tab.savedHistory
    tab.savedHistory = undefined
    void tab.view.webContents.navigationHistory.restore({ entries, index })
  }

  // Call immediately after this.ensureView(...) in syncVisibleViews() at :535, :549, :572 (+3)
  this.restoreIfDiscarded(fsTab) // :535 (and `tab` at :549, :572)
  ```
- **Exact LOC Required:** **+47 added / ~0 modified / -0 deleted (net +47, 47 touched).** Guards against discarding displayed (split/fullscreen), audible, loading, or in-flight tabs, and calls `navigationHistory.restore()` before any new navigation so scroll/form state and the back/forward stack survive (per Electron's `NavigationHistory` contract).
- **Impact & Tradeoffs / Caveats:** Reclaims **~80–400 MB per discarded background tab** (and its OS renderer process) while preserving `url`, `title`, `favicon`, and full back/forward history in `TabRecord`. Caveats: (1) on macOS, `app.getAppMetrics()[].memory.workingSetSize` includes compressed pages — for the main process itself use `process.getProcessMemoryInfo().private` (`electron.d.ts:25698`); (2) `setInterval` uses `unref()` so shutdown is never delayed; (3) `navigationHistory.restore()` triggers a fresh network/cache load on tab reactivation; (4) tabs with active WebSockets/unsaved in-memory JS state that aren't audible will reload when revisited.

---

### 6. Move 148 Renderer-Only `dependencies` to `devDependencies` & Drop Unused `electron-liquid-glass` (`P0`)

- **Native API & Docs Reference:** `electron-builder` copies **all** `package.json` `dependencies` (and `optionalDependencies`) into `app/node_modules/` unconditionally via `computeNodeModuleFileSets` (`ren-v5/node_modules/app-builder-lib/out/platformPackager.js:366-369`), even when `files:` omits `node_modules`. `devDependencies` are never copied (`https://www.electron.build/contents`).
- **Current Gap in Ren:** `dist/electron/index.js` requires **only** `electron`, `electron-playwright-mcp` (0 runtime deps), and Node built-ins. Yet `package.json:15-165` lists **148 renderer-only packages** (`429 MB` direct, excl. transitives — e.g. `@univerjs` `165 MB`, `mermaid` `75 MB`, `emojibase-data` `49 MB`, `lucide-react` `44 MB`, `streamdown` `43 MB`, `three` `37 MB`) under `dependencies`, which `electron-vite` already bundles into `dist/renderer/`. `optionalDependencies.electron-liquid-glass` (`package.json:181-183`) has **0 imports** anywhere in `electron/` or `src/`.
- **Native Implementation (Direct as Written):**
  ```json
  // package.json — keep ONLY this entry in "dependencies":
  "dependencies": {
    "electron-playwright-mcp": "file:../electron-playwright-mcp"
  }
  // Move the other 148 entries into "devDependencies" and delete "optionalDependencies" (:181-183).
  ```
  ```ts
  // electron.vite.config.ts:12
  external: ['electron', 'electron-playwright-mcp'],
  ```
- **Exact LOC Required:** **+0 added / ~149 modified (148 JSON relocations + 1 config edit) / -3 deleted (net −3, 152 touched).** Cannot be avoided via `files: ['!node_modules/**']` alone without risking fragile negation globs that accidentally exclude `electron-playwright-mcp`.
- **Impact & Tradeoffs / Caveats:** Strips **429 MB direct / ~1.0 GB+ including transitives** out of `Ren.app/Contents/Resources/app/node_modules/` (or `app.asar` once Item #3 lands!), dramatically reducing bundle size, build time, and macOS code-signing time. Also enables `npm ci --omit=dev` for lean runtime-only VPS images (once `dist/` is built in CI/builder stage).

---

### 7. Disable Chromium `SpareRendererForSitePerProcess` & Cap VPS V8 Heap (`P1`)

- **Native API & Docs Reference:** `app.commandLine.appendSwitch(the_switch: string, value?: string): void` (`electron.d.ts:6958`, `https://electronjs.org/docs/api/command-line`).
- **Current Gap in Ren:** `electron/main.ts:50-57` appends GPU switches only when `DISABLE_GPU` is true. Chromium keeps a warm spare renderer process allocated in the background (`SpareRendererForSitePerProcess`) by default, and sets no V8 heap cap on headless VPS renderers.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (right after line 57, before app.whenReady())
  app.commandLine.appendSwitch('disable-features', 'SpareRendererForSitePerProcess')
  if (IS_CLOUD_BROWSER) {
    app.commandLine.appendSwitch('js-flags', '--max-old-space-size=512 --optimize-for-size')
  }
  ```
- **Exact LOC Required:** **+4 added / ~0 modified / -0 deleted (net +4, 4 touched).** `disable-features` must precede `app.whenReady()`; `js-flags` is scoped to `IS_CLOUD_BROWSER` so heavy desktop web apps aren't OOM'd.
- **Impact & Tradeoffs / Caveats:** Saves **1 idle renderer process (~30–60 MB RAM)** across desktop and VPS; `--optimize-for-size` reduces V8 memory overhead at minor peak JS throughput cost. Caveats: (1) first navigation to a new origin incurs slightly higher cold-spawn latency without the spare renderer; (2) `appendSwitch('js-flags', ...)` applies to **renderer** processes only — capping the main process V8 heap requires `NODE_OPTIONS=--max-old-space-size=...` or CLI flags; (3) do **not** disable `site-per-process` on untrusted tabs without accepting reduced Spectre/origin isolation.

---

### 8. Consolidate 4 Isolated Overlay `Session`s into 1 `{ cache: false }` Partition (`P1`)

- **Native API & Docs Reference:** `session.fromPartition(partition: string, options?: FromPartitionOptions): Session` (`electron.d.ts:11934`, `FromPartitionOptions.cache: boolean` `:20776`, `https://electronjs.org/docs/api/session`).
- **Current Gap in Ren:** Four separate in-memory partitions — `ron-context-surface` (`electron/context-surface.ts:22,375`), `ron-repair-surface` (`electron/repair-surface.ts:48,156`), `ron-split-drop-surface` (`electron/split-drop-surface.ts:25,389`), and `ren-screen-access` (`electron/screen-access-surface.ts:10,97`) — duplicate identical deny-all permission handlers and omit `{ cache: false }`, allocating 4 separate Chromium `BrowserContext` / `NetworkContext` instances and 4 in-memory HTTP caches for surfaces with `connect-src 'none'` (or inline HTML) and zero cookies.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/overlay-session.ts (new, 7 lines)
  import { session, type Session } from 'electron'
  export function getOverlaySession(): Session {
    const s = session.fromPartition('ron-overlays', { cache: false })
    s.setPermissionRequestHandler((_wc, _p, cb) => cb(false))
    s.setPermissionCheckHandler(() => false)
    return s
  }

  // In each of: context-surface.ts, repair-surface.ts, split-drop-surface.ts, screen-access-surface.ts
  // - remove `session` from `import { ... } from 'electron'` (~1 each)
  // - add: import { getOverlaySession } from './overlay-session' (+1 each)
  // - delete `const ...PARTITION = '...'` (-1 each)
  // - replace `fromPartition` + 2 permission handler lines with: const surfaceSession = getOverlaySession() (~1, -2 each)
  ```
- **Exact LOC Required:** **+11 added / ~8 modified / -12 deleted (net −1, 31 touched).** Actually shrinks total code while guaranteeing `fromPartition` is called with `{ cache: false }` before first use (Electron ignores options if the partition already exists).
- **Impact & Tradeoffs / Caveats:** Reduces `Session` / `NetworkContext` count from **6 → 3** (`defaultSession`, `persist:default`, `ron-overlays`) and disables 4 redundant in-memory HTTP caches while preserving 100% isolation from both authenticated `defaultSession` and untrusted `persist:default`. All 4 surfaces share identical deny-all permissions and zero network access (`connect-src 'none'`), so sharing `ron-overlays` introduces no cross-trust boundary.

---

### 9. Idle-Destroy `quickAgentWindow` & Split `quick-agent.html` Off the 12 MB Main Bundle (`P1`)

- **Native API & Docs Reference:** `BrowserWindow.destroy(): void` (`electron.d.ts:2636`, `https://electronjs.org/docs/api/browser-window`), `BrowserWindow.isVisible(): boolean` (`electron.d.ts:2945`); `electron-vite` multi-page `renderer.build.rollupOptions.input` (`electron.vite.config.ts:45-49`).
- **Current Gap in Ren:** `toggleQuickAgent()` (`electron/main.ts:1508-1546`) loads `index.html#quick` (executing the entire **12 MB `index-YcSn7xy0.js`** via `src/main.tsx:6,13`) and only calls `win.hide()` on blur (`:1539`), leaving a second full Chromium renderer resident forever after pressing `Alt+Space` once.
- **Native Implementation (Direct as Written):**
  ```html
  <!-- quick-agent.html (new, 12 lines) -->
  <!DOCTYPE html>
  <html lang="en">
    <head>
      <meta charset="UTF-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <meta http-equiv="Content-Security-Policy" content="default-src 'self' http://localhost:*; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https: http://localhost:* http://127.0.0.1:*; connect-src 'self' http://localhost:* http://127.0.0.1:* https://*.supabase.co; font-src 'self' data:;" />
      <title>Ask Oubli</title>
    </head>
    <body class="bg-transparent">
      <div id="root"></div>
      <script type="module" src="/src/quick-agent.tsx"></script>
    </body>
  </html>
  ```
  ```tsx
  // src/quick-agent.tsx (new, 8 lines)
  import React from 'react'
  import ReactDOM from 'react-dom/client'
  import './styles/fonts.css'
  import './index.css'
  import { QuickAgent } from './QuickAgent'
  ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode><QuickAgent /></React.StrictMode>,
  )
  ```
  ```ts
  // src/main.tsx (delete line 6; simplify lines 13-17)
  // delete: import { QuickAgent, QUICK_AGENT_HASH } from './QuickAgent'
  <App /><OpeningSequenceGate /><ScreenSharePicker />

  // electron.vite.config.ts (inside renderer.build.rollupOptions.input, +1)
  'quick-agent': resolve(__dirname, 'quick-agent.html'),

  // electron/main.ts (inside quickAgent section :1488-1546)
  let quickAgentIdleTimer: NodeJS.Timeout | null = null
  const clearQuickAgentIdle = () => { if (quickAgentIdleTimer) { clearTimeout(quickAgentIdleTimer); quickAgentIdleTimer = null } }
  // in showQuickAgent(win):
  clearQuickAgentIdle()
  // replace win.on('blur', () => win.hide()):
  win.on('blur', () => {
    win.hide()
    clearQuickAgentIdle()
    quickAgentIdleTimer = setTimeout(() => { if (!win.isDestroyed() && !win.isVisible()) win.destroy() }, 60_000)
  })
  // in win.on('closed', ...):
  win.on('closed', () => { clearQuickAgentIdle(); if (quickAgentWindow === win) quickAgentWindow = null })
  // replace lines 1544-1545:
  if (process.env['ELECTRON_RENDERER_URL']) void win.loadURL(`${process.env['ELECTRON_RENDERER_URL']}/quick-agent.html`)
  else void win.loadFile(join(__dirname, '../renderer/quick-agent.html'))
  ```
- **Exact LOC Required:** **+28 added / ~5 modified / -5 deleted (net +23, 38 touched).** Separate HTML entry is mandatory for Rollup to tree-shake `App` out of Quick Agent; the 60 s idle timer keeps repeated `Alt+Space` toggles instant while reclaiming the process afterward.
- **Impact & Tradeoffs / Caveats:** Eliminates **1 permanent renderer process (~150–300 MB RAM)** after 60 s idle and removes `App` (Three.js, Mermaid, Tiptap, CodeMirror, Recharts, Shiki) from Quick Agent's parse/heap path. Caveat: add `https://mock.supabase.co` or custom `VITE_API_BASE_URL` origin to `quick-agent.html`'s `connect-src` if needed in production builds, and ensure `dev` `ELECTRON_RENDERER_URL` has no trailing slash (matches `context-surface.ts:562`).

---

### 10. Stop Preloading `panel-stream` (1.5 MB JS incl. Supabase) into `repair-surface` & `context-surface` (`P1`)

- **Native API & Docs Reference:** Vite / Rollup `build.rollupOptions.output.manualChunks` (used by `electron-vite` `5.0.0`, `electron.vite.config.ts:42-51`).
- **Current Gap in Ren:** `dist/renderer/repair-surface.html:10,12` and `dist/renderer/context-surface.html:27,29` both preload **`panel-stream-BPZ_HFfy.js` (`1,538,922 bytes` / `1.5 MB`)** and **`panel-stream-5HlflqoH.css` (`526 KB`)**. Inspection shows Rollup merged `react-dom`, `lucide`, `zustand`, `marked`, and **`@supabase/supabase-js` (543 occurrences)** into `panel-stream` — even though `RepairSurface` only imports `plainText()` (`src/components/agent-panel/RepairPanel.tsx:4`) and runs with `connect-src 'none'`.
- **Native Implementation (Direct as Written):**
  ```ts
  // src/lib/plain-text.ts (new, 13 lines — moved verbatim from src/lib/panel-stream.ts:386-397,443-445)
  const asRecord = (v: unknown): Record<string, unknown> =>
    v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {}
  export function plainText(value: unknown, indent = ''): string {
    if (value === undefined || value === null) return ''
    if (typeof value === 'string') return indent ? value.replace(/\n/g, `\n${indent}`) : value
    if (typeof value !== 'object') return String(value)
    if (Array.isArray(value)) return value.map((item) => plainText(item, indent)).filter(Boolean).join(`\n${indent}`)
    const entry = asRecord(value)
    if (typeof entry['text'] === 'string' && Object.keys(entry).length === 1) return plainText(entry['text'], indent)
    if ('json' in entry && Object.keys(entry).length === 1) return plainText(entry['json'], indent)
    return Object.entries(entry).filter(([, item]) => item !== undefined && item !== null && item !== '').map(([key, item]) =>
      item !== null && typeof item === 'object' ? `${key}:\n${indent}  ${plainText(item, `${indent}  `)}` : `${key}: ${plainText(item, indent)}`,
    ).join(`\n${indent}`)
  }

  // src/lib/panel-stream.ts (replace lines 386-397 with 1 line)
  export { plainText } from './plain-text'

  // src/components/agent-panel/RepairPanel.tsx (:4)
  import { plainText } from '@/lib/plain-text'

  // electron.vite.config.ts (inside renderer.build.rollupOptions, +6)
  output: {
    manualChunks(id) {
      if (id.includes('node_modules/@supabase/')) return 'vendor-supabase'
      if (id.includes('node_modules/react-dom/') || id.includes('node_modules/react/')) return 'vendor-react'
    },
  },
  ```
- **Exact LOC Required:** **+19 added / ~2 modified / -11 deleted (net +8, 32 touched).** Splitting both `plainText` (breaks the module edge) and `manualChunks` (stops Rollup coalescing Supabase into React's chunk) is required to drop `repair-surface.html` preloads.
- **Impact & Tradeoffs / Caveats:** Cuts `repair-surface.html` JS preload dramatically (no Supabase client, no `panel-stream` parser) and speeds up `RepairSurface` cold spawn (Item #2). **Caveat:** `src/context-surface.tsx:21` still imports `useAuthStore` (which pulls `vendor-supabase`), so `context-surface.html` only drops Supabase completely once `useAuthStore` is replaced with a plain auth-snapshot prop passed via `applyMirroredState`.

---

### 11. Bound `screen-share` `capturePage()` Backdrop, JPEG Thumbnails & Free `ScreenAccessSurface.icon` (`P1`)

- **Native API & Docs Reference:** `WebContents.capturePage()` (`electron.d.ts:17170`), `NativeImage.resize(options: ResizeOptions)` (`:9742`, `:22225`), `NativeImage.toJPEG(quality: number)` (`:9758`), `desktopCapturer.getSources()` (`:7474`, `https://electronjs.org/docs/api/desktop-capturer`).
- **Current Gap in Ren:**
  - `electron/main.ts:1598,1604` fetches `480×300` thumbnails for every window/screen and encodes every one as **lossless PNG** (`source.thumbnail.toDataURL()`), inflating IPC payloads sent to `ScreenSharePicker`.
  - `electron/main.ts:1613` calls `jpegDataUrl(await shown.webContents.capturePage())` with **no `maxEdge`**, encoding a full HiDPI (2× Retina = 4× pixels) bitmap into base64 for a dimmed background scrim.
  - `electron/screen-access-surface.ts:69,95,146` retains `this.icon` forever after `close()` and re-runs `this.icon.resize({ width: 128, height: 128 }).toDataURL()` on every `show()`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:1598, :1604, :1613
  const listed = await desktopCapturer.getSources({ types: ['screen', 'window'], thumbnailSize: { width: 320, height: 200 }, fetchWindowIcons: true })
  thumbnail: source.thumbnail.isEmpty() ? '' : jpegDataUrl(source.thumbnail, { quality: 70 }),
  const image = jpegDataUrl(await shown.webContents.capturePage(), { maxEdge: 1280, quality: 55 })

  // electron/screen-access-surface.ts (:69, :136-140, :146)
  private iconDataUrl: string | null = null
  // inside win.on('closed', ...):
  this.icon = null
  this.iconDataUrl = null
  // before/at loadURL (:146):
  this.iconDataUrl ??= this.icon.resize({ width: 128, height: 128 }).toDataURL()
  await win.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(HTML.replace('{{icon}}', this.iconDataUrl))}`)
  ```
- **Exact LOC Required:** **+4 added / ~4 modified / -0 deleted (net +4, 8 touched).** Keeps `appIcon` as PNG (`:1605`) to preserve alpha transparency.
- **Impact & Tradeoffs / Caveats:** Cuts `screen-share:choose` IPC payload and renderer `<img>` decode buffers by **~4–8×** on Retina displays and frees the cached icon `NativeImage` + base64 string when the macOS helper closes. `thumbnail` images are opaque rectangles so JPEG quality 70 is visually indistinguishable in picker cards.

---

### 12. Lazy-Start MCP App Sandbox Server & Disable `spellcheck` on Non-Editable Overlays (`P2`)

- **Native API & Docs Reference:** `WebPreferences.spellcheck?: boolean` (`electron.d.ts:18560`, default `true`, `https://electronjs.org/docs/api/structures/web-preferences`).
- **Current Gap in Ren:**
  - `electron/main.ts:1866` calls `void ensureMcpAppSandbox()` eagerly on every startup (including headless VPS), binding port `8935` even though `ipcMain.handle('mcp-apps:sandbox-origin')` (`:1891-1895`) already starts it lazily on first MCP App open.
  - `repair-surface.ts`, `split-drop-surface.ts`, `screen-access-surface.ts`, and `context-surface.ts` (`discoveryView`) leave `spellcheck` at its default `true` despite containing zero prose inputs. *(Checked: `widgetView` DOES contain `<input>`/`<textarea>` in `ContextAsk.tsx`, `ContextAgents.tsx`, `ContextTray.tsx`, `DreamReview.tsx`, and `SendToIssue.tsx`, so `widgetView` keeps `spellcheck: true`!)*
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts — delete line 1866:
  // (remove `void ensureMcpAppSandbox().catch((err) => console.error('MCP App sandbox startup error:', err))`)

  // electron/repair-surface.ts (after :167), electron/split-drop-surface.ts (after :399), electron/screen-access-surface.ts (after :125)
  spellcheck: false,

  // electron/context-surface.ts (after :387)
  spellcheck: surface === 'widget',
  ```
- **Exact LOC Required:** **+4 added / ~0 modified / -1 deleted (net +3, 5 touched).** Preserves spellcheck on `widgetView` text fields while turning it off on the 4 read-only / drag-HUD surfaces.
- **Impact & Tradeoffs / Caveats:** Eliminates an idle HTTP server listener on `:8935` (and keeps VPS port surface cleaner); prevents Chromium from attaching Hunspell spellcheckers to 4 non-editable views. Note: Chromium loads the spellchecker service per `Session`, so combined with Item #8 (`ron-overlays`), keeping `widgetView` spellcheck-enabled still uses the shared session's single dictionary — zero extra cost.

---

### 13. Add `Cache-Control` + `defaultSession.setCodeCachePath` & Prune 16 Unused `public/` Assets (`P2`)

- **Native API & Docs Reference:** `Session.setCodeCachePath(path: string): void` (`electron.d.ts:12785`, `https://electronjs.org/docs/api/session`).
- **Current Gap in Ren:** `serveRenderer()` (`electron/main.ts:1680-1691`) returns no `Cache-Control` header (so every spawn of `quickAgentWindow`, `contextSurface`, or `repairSurface` re-reads hashed assets from disk and defeats V8 bytecode caching), never retains `server` to close on `will-quit`, and `defaultSession` never calls `setCodeCachePath` (unlike `tabSession` at `:1402`). Separately, **16 of 19 files in `public/`** (`3,360 KB` / `3.28 MB`) have **0 references** across the repo and are copied into every `dist/renderer/` build.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (above serveRenderer :1680, inside :1689, inside will-quit :1875, inside app.isPackaged :1852)
  let rendererServer: Server | null = null
  // inside serveRenderer():
  rendererServer = server
  const cacheControl = path.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache'
  response.writeHead(200, { 'Content-Type': RENDERER_TYPES[extname(file)] ?? 'application/octet-stream', 'Cache-Control': cacheControl })
  // inside app.on('will-quit'):
  rendererServer?.close()
  rendererServer = null
  // inside if (app.isPackaged) (:1852):
  try { session.defaultSession.setCodeCachePath(join(app.getPath('userData'), 'shell-code-cache')) } catch {}
  ```
  Delete the 16 unreferenced files from `public/`: `5050LOGO.png`, `Logo light.png`, `Logo.png`, `chat-ui.svg`, `coding-agent-building-v2.svg`, `darkkcon.png`, `favicon.png`, `holographic-code-ui.svg`, `holographic-message-bubble.svg`, `kanban-board.svg`, `logo512.png`, `logobig.png`, `logotransparent.png`, `ron-extraction-blob.svg`, `ron-logo-dark.png`, `ron-logo-light.png` (keep `icon.png`, `ren-app-icon.png`, `ren-mark.svg`).
- **Exact LOC Required:** **+6 added / ~1 modified / -0 deleted (net +6, 7 touched)** + 16 deleted unused asset files.
- **Impact & Tradeoffs / Caveats:** **−3.28 MB** (`3,360 KB`) in `dist/renderer/`; enables HTTP caching + V8 code cache for the packaged shell (`mainWindow`, `quickAgentWindow`, overlays) on repeat launches. Verify no external bookmark/doc links to deleted `public/` filenames before deleting.

---

### 14. Lazy-Load Non-Shell Routes Out of `index-YcSn7xy0.js` (`12 MB`) (`P2`)

- **Native API & Docs Reference:** Vite / Rollup dynamic `import()` code splitting with React 19 `React.lazy` (already wrapped by `RouteShell`'s `<Suspense fallback={<AppLoadingScreen />}>` at `src/App.tsx:302-310`).
- **Current Gap in Ren:** Only 2 dynamic `import()` calls exist in `src/` (`@tiptap/extension-emoji` in `SlashCommandMenu.tsx:477` and Univer `./engine` in `GridView.tsx:46,257`). `src/App.tsx:17-19` eagerly imports `SignInPage`, `OnboardingPage`, and `AIElementsShowcase`, contributing to the **12 MB `index-YcSn7xy0.js`** chunk parsed synchronously on startup.
- **Native Implementation (Direct as Written):**
  ```tsx
  // src/App.tsx (:1 and :17-19)
  import { Component, Suspense, lazy, useEffect, useState, type ReactNode } from 'react'
  const SignInPage = lazy(() => import('@/pages/SignInPage').then((m) => ({ default: m.SignInPage })))
  const OnboardingPage = lazy(() => import('@/pages/OnboardingPage').then((m) => ({ default: m.OnboardingPage })))
  const AIElementsShowcase = lazy(() => import('@/pages/AIElementsShowcase').then((m) => ({ default: m.AIElementsShowcase })))
  ```
- **Exact LOC Required:** **+0 added / ~4 modified / -0 deleted (net 0, 4 touched).** Reuses the existing `RouteShell` `<Suspense>` boundary with zero new wrapper code.
- **Impact & Tradeoffs / Caveats:** Immediate startup parse/heap reduction by deferring the dev-only `AIElementsShowcase`, `SignInPage`, and `OnboardingPage` until navigated to. *Follow-on beyond this 4-line step:* the remaining bulk in `index-YcSn7xy0.js` (`12 MB`) and `assets/` (`51.5 MB` across 553 JS files) comes from statically imported `mermaid`, `shiki`, `katex`, `recharts`, `three`, `codemirror`, and `tiptap` (plus 29 diagram chunks and Shiki language grammars); lazy-loading those behind feature boundaries will yield the biggest renderer JS heap reduction.

---

## Total LOC Rollup

| Tier | Items | Added | Modified | Deleted | Net LOC | Total Touched | Key Quantified Impact |
|---|---|---|---|---|---|---|---|
| **P0 only** | #1–#6 | +54 | ~156* | -6 | **+48** | 216* | **~370–750 MB idle RAM** + **~80–400 MB/idle tab**, **−44.4 MB** Electron/icon, **−429 MB direct (~1 GB+ total)** packaged `node_modules` |
| **P0 + P1** | #1–#11 | +120 | ~175* | -34 | **+86** | 329* | Adds **−2 idle renderers** (`SpareRenderer`, idle `QuickAgent`), **6 → 3 `Session`s**, drops Supabase/`panel-stream` from `repair-surface`, **4–8× smaller** screen-share buffers |
| **All items** | #1–#14 | +130 | ~180* | -35 | **+95** | 345* | Adds lazy `:8935` sandbox, `spellcheck: false` on 4 views, **−3.28 MB** `public/` + shell V8 code cache, lazy non-shell routes |

*\*Includes 148 pure JSON line relocations in `package.json` (`dependencies` → `devDependencies`, Item #6). Excluding JSON relocations: P0 = **+54 / ~8 / -6 (net +48, 68 touched)**; P0+P1 = **+120 / ~27 / -34 (net +86, 181 touched)**; All = **+130 / ~32 / -35 (net +95, 197 touched)**.*
