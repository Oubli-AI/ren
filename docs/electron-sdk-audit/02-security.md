# Electron 39 Security Hardening Audit — Ren

- **Scope:** Binary hardening (`@electron/fuses` / `electronFuses`), `safeStorage`, `webPreferences`, `session` permission/device/network handlers, IPC `event.senderFrame` validation (all 65 handlers), navigation/redirect/`will-attach-webview`/`setWindowOpenHandler`, response headers/CSP/`webRequest`/`protocol.handle`, `shell.openExternal`, untrusted-tab JS execution isolation, MCP App sandbox, loopback servers, and `electron-playwright-mcp` exposure.
- **Target Runtime:** Electron **39.8.10** (verified against `/Users/tims-stuff/.gemini/antigravity/worktrees/ren-v5/node_modules/electron/electron.d.ts`, `@electron/fuses/dist/config.d.ts`, and `app-builder-lib/out/configuration.d.ts`).
- **Audited Codebase (read-only):** `electron/*.ts` (11 files, 4,591 LOC), `electron.vite.config.ts`, `electron-builder.config.js`, `package.json`, `index.html`, `repair-surface.html`, `context-surface.html`, `src/api/supabase.ts`, `src/QuickAgent.tsx`, `src/components/agent-panel/McpAppView.tsx`, and sibling `../electron-playwright-mcp/src/electron/index.ts`.
- **Official Docs:** [Electron Security Checklist](https://www.electronjs.org/docs/latest/tutorial/security), [Fuses](https://www.electronjs.org/docs/latest/tutorial/fuses).

---

## Current Baseline (Already Implemented — Not Re-Recommended)

| Control | Current State in Ren | Evidence |
|---|---|---|
| Renderer isolation flags | `sandbox: true`, `contextIsolation: true`, `nodeIntegration: false` on all 7 constructors | `electron/main.ts:808-810,1259-1261,1532-1534`; `context-surface.ts:383-385`; `repair-surface.ts:163-165`; `screen-access-surface.ts:122-124`; `split-drop-surface.ts:395-397` |
| Same-origin & unsafe flags | `webSecurity: true` explicit on all 4 surfaces and default `true` elsewhere; `allowRunningInsecureContent`, `webviewTag`, `navigateOnDragDrop`, `experimentalFeatures`, `enableBlinkFeatures` unset (all safe defaults per `electron.d.ts:18367,18439,18460,18482,18583,18594`) | All 7 constructors above |
| Preload surface | `contextBridge.exposeInMainWorld` in all 4 preloads; no raw `ipcRenderer` or Node globals exposed (`preload.ts:245-248` fallback branch is dead under `contextIsolation: true`) | `preload.ts:241`; `context-surface-preload.ts:65`; `repair-surface-preload.ts:26`; `screen-access-preload.ts:13` |
| Surface session isolation | All 4 helper surfaces use dedicated in-memory partitions (no `persist:` prefix) with deny-all `setPermissionCheckHandler` / `setPermissionRequestHandler` | `context-surface.ts:22,375-377`; `repair-surface.ts:48,156-158`; `screen-access-surface.ts:10,97-99`; `split-drop-surface.ts:25,389-391` |
| Tab permission baseline | `tabSession` (`persist:default`) restricts `setPermissionCheckHandler` and `setPermissionRequestHandler` to `['fullscreen', 'clipboard-sanitized-write']` | `electron/main.ts:1404-1410` |
| Display media guard | `defaultSession.setDisplayMediaRequestHandler` checks `request.userGesture`, `validateIpcSender(request.frame)`, and `request.frame === win.webContents.mainFrame` | `electron/main.ts:1412-1419` |
| Popup blocking | `setWindowOpenHandler` returns `{ action: 'deny' }` on every `BrowserWindow` and `WebContentsView` | `main.ts:871,1275,1541`; `context-surface.ts:399`; `repair-surface.ts:172`; `screen-access-surface.ts:133`; `split-drop-surface.ts:404` |
| Surface webview blocking | `will-attach-webview` already prevented on two surfaces | `context-surface.ts:421`; `repair-surface.ts:174` |
| Isolated selection reads | `executeJavaScriptInIsolatedWorld(1001, ...)` already used for Ask-Ron selection capture | `electron/main.ts:250,280` |
| `shell.openExternal` exposure | Not exposed via any renderer IPC channel; only called with `x-apple.systempreferences:` | `electron/main.ts:1594,2489` |
| TLS verification | Default Chromium cert verification intact (no `setCertificateVerifyProc` bypass, no `ignore-certificate-errors` switch, no `certificate-error` override) | Verified across `electron/*.ts` |
| Meta CSP baseline | `<meta http-equiv="Content-Security-Policy">` present on shell, helper HTML pages, and inline data URLs (`connect-src 'none'` on repair/context surfaces) | `index.html:7`; `repair-surface.html:7`; `context-surface.html:9`; `screen-access-surface.ts:19`; `split-drop-surface.ts:41` |
| Two-origin MCP App sandbox | Separate `127.0.0.1:8935` server, `GET`/`HEAD` only, `404` outside `/sandbox.html`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` | `electron/mcp-app-sandbox.ts:169-203` |

---

## Executive Summary

Ordered by Priority (`P0` → `P1` → `P2`), then Impact/LOC ratio. All LOC counts are exact code lines (`+added / ~modified / -removed`, net delta) matching the snippets below line-for-line.

| # | Priority | Feature | Native Electron 39 API | Target File(s) | Exact LOC | Expected Impact |
|---|---|---|---|---|---|---|
| 1 | **P0** | Strict `event.senderFrame` & exact-origin validation (all 65 IPC handlers) | `IpcMainEvent.senderFrame`, `IpcMainInvokeEvent.senderFrame` | `electron/main.ts`, `context-surface.ts`, `repair-surface.ts`, `screen-access-surface.ts` | `+12 / ~20 / -5` (net `+7`) | Closes `file://` trust bypass, subframe IPC bypass on 48/52 `main.ts` + 13/13 surface handlers, spoofable `.includes()`, and `new URL()` crash |
| 2 | **P0** | URL-scheme allowlist for `loadURL`, `setWindowOpenHandler`, and navigation IPC | `webContents.setWindowOpenHandler`, `loadURL` callers | `electron/main.ts` | `+11 / ~6 / -0` (net `+11`) | Blocks `file://`, `javascript:`, and `data:` loads via tab `window.open`, `create-tab`, `browser:navigate`, `tabs:navigate`, and stray-window adoption |
| 3 | **P0** | Stop blanket `X-Frame-Options` / `frame-ancestors` stripping & `Sec-Fetch-Dest` spoofing | `WebRequest.onHeadersReceived`, `WebRequest.onBeforeSendHeaders` | `electron/main.ts` | `+8 / ~2 / -0` (net `+8`) | Restores clickjacking & Fetch-Metadata defense for loopback, MCP sandbox, Supabase, and OAuth subframes; adds `nosniff` on shell `mainFrame` |
| 4 | **P0** | Global `web-contents-created`: `will-attach-webview`, `will-redirect`, `file:` nav block | `app.on('web-contents-created')`, `will-attach-webview`, `will-redirect` | `electron/main.ts`, `split-drop-surface.ts` | `+17 / ~2 / -1` (net `+16`) | Closes zero-`will-redirect` bypass on all 7 views, missing `will-attach-webview` on 5 views, `mainWindow` `file:` nav, and `split-drop-surface` `data:` nav |
| 5 | **P0** | `app.enableSandbox()` + `session-created` device/permission lockdown | `app.enableSandbox()`, `app.on('session-created')`, `setDevicePermissionHandler`, `setDisplayMediaRequestHandler`, `setUSBProtectedClassesHandler`, `setBluetoothPairingHandler`, `select-*-device` | `electron/main.ts` | `+25 / ~5 / -2` (net `+23`) | Forces OS sandbox globally (incl. MCP windows); closes WebUSB/HID/Serial/BT/screen-share gaps on tabs & surfaces; fixes macOS denied-media `callback(true)` bug |
| 6 | **P1** | Isolate untrusted-tab DOM scraping in isolated JS world | `webContents.executeJavaScriptInIsolatedWorld` | `electron/main.ts` | `+3 / ~9 / -0` (net `+3`) | Prevents malicious webpages from monkey-patching `Array.from`, `querySelectorAll`, `getSelection`, etc. to poison agent context or cursor injection |
| 7 | **P1** | Gate unauthenticated `electron-playwright-mcp` & CDP port `9222` in packaged builds | `app.commandLine.appendSwitch('remote-debugging-address', '127.0.0.1')` | `electron/main.ts` | `+7 / ~1 / -0` (net `+7`) | Eliminates unauthenticated local RCE/CDP exposure (`requireApproval: false`, `POST /window/create` arbitrary `loadFile`) in packaged `Ren.app` |
| 8 | **P1** | Enable `asar: true` & flip all 8 Electron 39 `electronFuses` | `FuseOptionsV1` (`electron-builder` v26) / `@electron/fuses` `FuseV1Options` | `electron-builder.config.js` | `+10 / ~1 / -0` (net `+10`) | Disables `RunAsNode`, `NODE_OPTIONS`, `--inspect`, and `file://` extra privileges; enables ASAR integrity validation & cookie encryption on disk |
| 9 | **P1** | Harden `serveRenderer()` HTTP server (DoS crash, `Host` check, HTTP CSP, block `.map`) | Loopback HTTP handler paired with `index.html` | `electron/main.ts` | `+12 / ~2 / -0` (net `+12`) | Fixes unhandled `URIError` main-process crash on malformed `%`, DNS-rebinding, missing HTTP CSP/`frame-ancestors 'none'`, and source-map exposure |
| 10 | **P1** | Harden `mcp-app-sandbox.ts` (`frame-ancestors`, origin lock, CSP & `sandbox` allowlist) | Two-origin HTTP sandbox paired with `McpAppView.tsx` | `electron/mcp-app-sandbox.ts`, `electron/main.ts` | `+16 / ~10 / -2` (net `+14`) | Stops arbitrary localhost/web framing, wildcard `?csp=` injection, `postTargetOrigin = "*"`, and unsafe `params.sandbox` escalation (`allow-top-navigation`) |
| 11 | **P1** | `safeStorage`-backed encrypted token store (replace plaintext Supabase `localStorage`) | `safeStorage.isEncryptionAvailable`, `encryptString`, `decryptString` | `electron/main.ts`, `electron/preload.ts`, `src/api/supabase.ts` | `+34 / ~1 / -0` (net `+34`) | Moves Supabase `access_token`/`refresh_token` out of plaintext Chromium `localStorage` into OS Keychain/DPAPI/libsecret-encrypted disk storage |
| 12 | **P2** | `webPreferences` (`safeDialogs: true`, drop `plugins: true` on shell) & `quickAgentWindow` minimal preload | `WebPreferences.safeDialogs`, `WebPreferences.plugins`, dedicated preload | `electron/main.ts`, `electron/quick-agent-preload.ts`, `electron.vite.config.ts` | `+13 / ~2 / -1` (net `+12`) | Stops tab alert-loop DoS, shrinks privileged shell plugin surface, and drops 49 unnecessary IPC APIs from `quickAgentWindow` |
| 13 | **P2** | Harden `auth:oauth-redirect` listener (`Host`, 3-min TTL, headers) & `shell.openExternal` allowlist | `shell.openExternal` guard | `electron/main.ts` | `+14 / ~4 / -1` (net `+13`) | Stops malformed `Host` crash, leaked loopback listener, missing response security headers, and unvalidated `kind` in `media:open-settings` |
| 14 | **P2** | Migrate packaged renderer from HTTP `localhost:5173` to `protocol.handle('ron-app', ...)` | `protocol.registerSchemesAsPrivileged`, `protocol.handle` | `electron/main.ts` | `+18 / ~2 / -2` (net `+16`) | Removes open localhost renderer port entirely; pairs cleanly with `GrantFileProtocolExtraPrivileges: false` (requires CORS + `localStorage` migration) |

---

## Detailed Recommendations

### 1. Strict `event.senderFrame` & Exact-Origin IPC Validation (All 65 Handlers) — **P0**

- **Native API & Docs Reference:** `IpcMainEvent.senderFrame` (`electron.d.ts:8833`), `IpcMainInvokeEvent.senderFrame` (`electron.d.ts:8861`), `WebFrameMain.origin` (`electron.d.ts:18301`), [IPC Security](https://www.electronjs.org/docs/latest/tutorial/security#17-validate-the-sender-of-all-ipc-messages).
- **Current Gap in Ren:**
  - `validateIpcSender` (`electron/main.ts:146-150`) calls `new URL(frame.url)` without `try/catch` (throws on empty/malformed URLs), trusts **any** `file:` URL (dangerous because `electron-builder.config.js:32` registers `.html`/`.htm`/`.xhtml` file associations and `main.ts:1783,1807-1810` opens arbitrary local HTML files), and does not verify `frame` is the main frame.
  - **48 of 52** `ipcMain` handlers in `main.ts` omit `event.senderFrame === mainWindow.webContents.mainFrame` (only lines `1582`, `2212`, `2221`, `2235` check it); `quick-agent:hide` (`1548`) and `quick-agent:send` (`1554`) do not pin `quickAgentWindow.webContents.mainFrame`.
  - **All 13** surface handlers validate `event.sender` / `sender.mainFrame.url` instead of `event.senderFrame`: `context-surface.ts:85,106,111,120,145,158,176,187,192` (9 handlers), `repair-surface.ts:71,77` (2 handlers), `screen-access-surface.ts:76,81` (2 handlers). Additionally, `context-surface.ts:215` and `repair-surface.ts:90` use spoofable substring checks (`url.includes('context-surface.html')`, `url.includes('repair-surface')`).
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (replaces lines 146-150; 46 other handlers inherit `target = mainWindow` automatically)
  const RENDERER_INDEX_PATH = normalize(join(__dirname, '../renderer/index.html'))

  function matchesEntry(rawUrl: string, entry: { url?: string; file?: string }): boolean {
    try {
      const parsed = new URL(rawUrl)
      if (entry.url) return parsed.origin === new URL(entry.url).origin
      return Boolean(entry.file) && parsed.protocol === 'file:' && normalize(fileURLToPath(parsed)) === normalize(entry.file!)
    } catch { return false }
  }

  function validateIpcSender(frame: Electron.WebFrameMain | null, target: BrowserWindow | null = mainWindow): boolean {
    if (!frame || !target || target.isDestroyed() || target.webContents.isDestroyed()) return false
    if (frame !== target.webContents.mainFrame) return false
    const devUrl = process.env['ELECTRON_RENDERER_URL']
    return matchesEntry(frame.url, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })
  }
  // electron/main.ts:1549 & 1555 (only two handlers owned by quickAgentWindow):
  if (!validateIpcSender(event.senderFrame, quickAgentWindow)) return
  if (!validateIpcSender(event.senderFrame, quickAgentWindow)) throw new Error('Untrusted sender')
  ```
  ```ts
  // electron/context-surface.ts (replaces lines 200-216; update 9 call sites: event.sender -> event.senderFrame)
  private trusted(frame: Electron.WebFrameMain | null): boolean {
    if (!frame) return false
    const matchesWidget = this.widgetView !== null && !this.widgetView.webContents.isDestroyed() && frame === this.widgetView.webContents.mainFrame
    const matchesDiscovery = this.discoveryView !== null && !this.discoveryView.webContents.isDestroyed() && frame === this.discoveryView.webContents.mainFrame
    if (!matchesWidget && !matchesDiscovery) return false
    try {
      const parsed = new URL(frame.url)
      const entry = this.host.entry()
      if (entry.url) return parsed.origin === new URL(entry.url).origin && parsed.pathname === new URL(entry.url).pathname
      return Boolean(entry.file) && parsed.protocol === 'file:' && normalize(fileURLToPath(parsed)) === normalize(entry.file!)
    } catch { return false }
  }
  ```
  ```ts
  // electron/repair-surface.ts (replaces lines 85-91; update lines 72 & 78: event.sender -> event.senderFrame)
  private trusted(frame: Electron.WebFrameMain | null): boolean {
    if (!frame || !this.view || this.view.webContents.isDestroyed() || frame !== this.view.webContents.mainFrame) return false
    try {
      const parsed = new URL(frame.url)
      const entry = this.host.entry()
      if (entry.url) return parsed.origin === new URL(entry.url).origin && parsed.pathname === new URL(entry.url).pathname
      return Boolean(entry.file) && parsed.protocol === 'file:' && normalize(fileURLToPath(parsed)) === normalize(entry.file!)
    } catch { return false }
  }
  ```
  ```ts
  // electron/screen-access-surface.ts:78 & 82 (event.sender -> event.senderFrame mainFrame check)
  if (!this.win || this.win.isDestroyed() || event.senderFrame !== this.win.webContents.mainFrame || !bundle || !this.icon) return
  if (this.win && !this.win.isDestroyed() && event.senderFrame === this.win.webContents.mainFrame) this.close()
  ```
- **Exact LOC Required:** `+12 / ~20 / -5` (net `+7` lines; `main.ts`: 12 added/replaced replacing 5 lines at `146-150` + 2 modified at `1549,1555`; `context-surface.ts`: 11-line helper replacing 17 lines + 9 call sites + 1 import; `repair-surface.ts`: 9-line helper replacing 7 lines + 2 call sites + 1 import; `screen-access-surface.ts`: 2 modified lines). Cannot be shorter because `new URL()` + `fileURLToPath()` + `mainFrame` identity must all be checked per surface entry to defeat both subframe spoofing and `file://` path collisions.
- **Impact & Tradeoffs / Caveats:** Verified `src/QuickAgent.tsx` (mounted standalone at `src/main.tsx:13`) calls only `quickAgent.{hide,onShown,send}`; `useTheme`, `projectsStore`, and `ContextPicker` make zero `window.electron` calls, so defaulting `target = mainWindow` causes zero regressions. `context-surface.ts` and `repair-surface.ts` add `import { normalize } from 'node:path'` / `import { fileURLToPath } from 'node:url'` (included in the `#1` LOC count above).

---

### 2. URL-Scheme Allowlist for `loadURL`, `setWindowOpenHandler`, and Navigation IPC — **P0**

- **Native API & Docs Reference:** `webContents.setWindowOpenHandler` (`electron.d.ts:17730`), [Security §14](https://www.electronjs.org/docs/latest/tutorial/security#14-disable-or-limit-creation-of-new-windows).
- **Current Gap in Ren:**
  - `TabsManager.ensureView` `setWindowOpenHandler` (`electron/main.ts:868-872`) passes **unvalidated `url`** directly to `this.create(undefined, url)` → `loadURL(url)` (unlike `mainWindow` at `1274`).
  - `browser:navigate` (`1979`), `create-tab` (`2242`), and `tabs:navigate` (`2281`) pass arbitrary renderer strings (`file:///etc/passwd`, `javascript:...`, `data:text/html,...`) straight to `loadURL(url)` (`482`, `736`). `src/lib/navigable-url.ts:7` comments that `browser:navigate` uses it, yet `main.ts` never imports it.
  - Stray-window adoption (`electron/main.ts:1212-1230`) feeds unvalidated `wc.getURL()` to `tabsManager.create(undefined, url || 'about:blank')`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (helper + call sites in TabsManager.create, navigateTab, setWindowOpenHandler, adopt)
  function isAllowedTabUrl(raw: string, allowLocalHtml = false): boolean {
    if (raw === 'about:blank' || raw.startsWith('ron://')) return true
    try {
      const { protocol, pathname } = new URL(raw)
      if (protocol === 'http:' || protocol === 'https:') return true
      return allowLocalHtml && protocol === 'file:' && /\.x?html?$/i.test(pathname) && existsSync(fileURLToPath(raw))
    } catch { return false }
  }
  // In TabsManager.create (line 470) & navigateTab (line 728): accept optional `allowLocalHtml = false`
  if (!isAllowedTabUrl(url, allowLocalHtml)) return { success: false, isExternal: false, url } // create: throw or fall back to 'about:blank'
  // In TabsManager.ensureView setWindowOpenHandler (line 868):
  if (isAllowedTabUrl(url) && /^https?:\/\//i.test(url)) { const created = this.create(undefined, url); this.switch(created.id) }
  // In browser-window-created adopt (line 1223):
  const safeUrl = isAllowedTabUrl(url) ? url : 'about:blank'
  // In flushLinks (line 1788): pass allowLocalHtml = true
  tabsManager.switch(tabsManager.create(undefined, url, true).id)
  ```
- **Exact LOC Required:** `+11 / ~6 / -0` (net `+11`). Cannot be shorter because `ron://`, `about:blank`, `http(s):`, and OS `open-file` local HTML have distinct trust boundaries that must all be checked via `new URL()` (regex alone misses malformed URLs and encoded extensions).
- **Impact & Tradeoffs / Caveats:** Preserves OS `open-file` HTML viewer (`main.ts:1807-1810`) and `ron://` internal routes while stopping untrusted websites, compromised renderers, and `electron-playwright-mcp` stray popups from loading `file:///etc/passwd`, `data:`, or `javascript:` URLs. Also note `browser:navigate` should reject non-URLs or import `toNavigableUrl` from `src/lib/navigable-url.ts` before `isAllowedTabUrl`.

---

### 3. Stop Blanket `X-Frame-Options` / `frame-ancestors` Stripping & `Sec-Fetch-Dest` Spoofing — **P0**

- **Native API & Docs Reference:** `WebRequest.onHeadersReceived` (`electron.d.ts:18677`), `WebRequest.onBeforeSendHeaders` (`electron.d.ts:18644`), [Security §7](https://www.electronjs.org/docs/latest/tutorial/security#7-define-a-content-security-policy).
- **Current Gap in Ren:**
  - `electron/main.ts:1370-1392` strips `X-Frame-Options` and CSP `frame-ancestors` on **every** `subFrame` loaded in `session.defaultSession` — including `http://127.0.0.1:8935/sandbox.html` (MCP App sandbox), `http://localhost:*`, Supabase, OAuth identity providers, and embedded third-party sites inside `mainWindow` (`EmbedTabs`, `SitePreviewModal`, `UniversalResultCard`).
  - `electron/main.ts:1342-1368` rewrites `Sec-Fetch-Dest: iframe` → `document` on every `subFrame`, defeating server-side framing/CSRF Fetch-Metadata protections.
  - Because `defaultSession` also carries the `ren_token` cookie (`main.ts:1859-1861`, `sameSite: 'no_restriction'`), any clickjacked or framed page shares the shell's session cookie jar.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (guard at top of onBeforeSendHeaders:1345 and onHeadersReceived:1373)
  function isProtectedFrameOrigin(rawUrl: string): boolean {
    try {
      const { hostname } = new URL(rawUrl)
      return hostname === 'localhost' || hostname === '127.0.0.1' || hostname === '[::1]' ||
        hostname.endsWith('.supabase.co') || /^(accounts\.google|github|login\.)/.test(hostname)
    } catch { return true }
  }
  // In onBeforeSendHeaders (line 1359): replace `if (details.resourceType === 'subFrame')` with:
  if (details.resourceType === 'subFrame' && !isProtectedFrameOrigin(details.url)) {
  // In onHeadersReceived (line 1373): never strip headers on protected origins; enforce nosniff on mainFrame
  if (details.resourceType === 'mainFrame' && details.responseHeaders) {
    callback({ responseHeaders: { ...details.responseHeaders, 'X-Content-Type-Options': ['nosniff'] } })
    return
  }
  if (details.resourceType !== 'subFrame' || !details.responseHeaders || isProtectedFrameOrigin(details.url)) {
    callback(details.responseHeaders ? { responseHeaders: details.responseHeaders } : {})
    return
  }
  ```
- **Exact LOC Required:** `+8 / ~2 / -0` (net `+8`, minimal compatibility-preserving guard; **preferred long-term:** delete lines `1359-1365` and `1370-1392` completely, `-29` LOC, once `EmbedTabs`/`SitePreviewModal` use `WebContentsView` on `SESSION_PARTITION`). Cannot be shorter without either breaking `EmbedTabs`/`SitePreviewModal` today or leaving loopback/OAuth/MCP sandbox frames unprotected.
- **Impact & Tradeoffs / Caveats:** Restores `frame-ancestors` enforcement for `mcp-app-sandbox` (#10), `localhost` backend/UI, Supabase, and OAuth frames immediately without breaking YouTube embeds (`isYouTubeEmbed`) or third-party `EmbedTabs` previews. Note: `SitePreviewModal.tsx:5` already ships fallback UI for unframeable sites, so removing stripping entirely is viable if product approves.

---

### 4. Global `web-contents-created`: `will-attach-webview`, `will-redirect`, & `file:` Nav Block — **P0**

- **Native API & Docs Reference:** `app.on('web-contents-created')` (`electron.d.ts:885`), `webContents.on('will-attach-webview')` (`electron.d.ts:16735`), `webContents.on('will-redirect')` (`electron.d.ts:16958`), `webContents.on('will-frame-navigate')` (`electron.d.ts:16808`), [Security §12–13](https://www.electronjs.org/docs/latest/tutorial/security#13-disable-or-limit-navigation).
- **Current Gap in Ren:**
  - **Zero** `will-redirect` handlers exist anywhere in `electron/` — a server 302 bypasses every `will-navigate` handler (`main.ts:1280`, `1542`, `context-surface.ts:401`, `repair-surface.ts:173`, `screen-access-surface.ts:134`, `split-drop-surface.ts:405`), and tab `WebContentsView`s have neither `will-navigate` nor `will-redirect`.
  - `will-attach-webview` is missing on `mainWindow`, `quickAgentWindow`, `screenAccessSurface`, `splitDropSurface`, and all tab views (only `context-surface.ts:421` and `repair-surface.ts:174` block it).
  - `mainWindow` `will-navigate` (`main.ts:1283`) trusts any `file:` URL; `split-drop-surface.ts:405-407` allows navigating to any `data:text/html` URL (`loadURL` does not trigger `will-navigate`, so allowing it is pure attack surface).
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (top-level before app.whenReady)
  app.on('web-contents-created', (_event, wc) => {
    wc.on('will-attach-webview', (event) => event.preventDefault())
    wc.on('will-redirect', (event) => {
      if (wc === mainWindow?.webContents || wc === quickAgentWindow?.webContents) {
        const devUrl = process.env['ELECTRON_RENDERER_URL']
        if (!matchesEntry(event.url, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) event.preventDefault()
        return
      }
      if (!isAllowedTabUrl(event.url)) event.preventDefault()
    })
  })
  // electron/main.ts:1283 (replace blanket `file:` check in mainWindow will-navigate):
  const devUrl = process.env['ELECTRON_RENDERER_URL']
  if (matchesEntry(event.url, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) return
  // electron/main.ts (inside TabsManager.ensureView): block untrusted tab main-frame nav to non-http(s)
  tab.view.webContents.on('will-navigate', (event) => {
    if (!isAllowedTabUrl(event.url)) event.preventDefault()
  })
  // electron/split-drop-surface.ts:405-407 (replace conditional check):
  wc.on('will-navigate', (event) => event.preventDefault())
  ```
- **Exact LOC Required:** `+17 / ~2 / -1` (net `+16`). Cannot be shorter because `will-redirect` requires distinct policy for shell/quick-agent (exact app entry only) versus external tabs (http/https/about:blank/ron: only), and `will-attach-webview` must bind globally for MCP-created windows too.
- **Impact & Tradeoffs / Caveats:** Also prevents any `context-surface` / `repair-surface` / `screen-access-surface` 302 redirect (`isAllowedTabUrl` blocks non-http(s) globally; note helper surfaces already load local entries and never intentionally redirect to `http(s)`, so blocking `http(s)` on those 3 sessions via `wc.on('will-redirect', e => e.preventDefault())` is even stricter if added per-surface). `will-frame-navigate` is intentionally **not** blocked on `mainWindow` because `EmbedTabs`/`SitePreviewModal`/YouTube navigate cross-origin subframes.

---

### 5. `app.enableSandbox()` + `session-created` Permission & Device Lockdown — **P0**

- **Native API & Docs Reference:** `app.enableSandbox()` (`electron.d.ts:1039`), `app.on('session-created')` (`electron.d.ts:811`), `session.setDevicePermissionHandler` (`electron.d.ts:12800`), `session.setDisplayMediaRequestHandler` (`electron.d.ts:12817`), `session.setPermissionCheckHandler` (`electron.d.ts:12834`), `session.setPermissionRequestHandler` (`electron.d.ts:12843`), `session.setUSBProtectedClassesHandler` (`electron.d.ts:12925`), `session.setBluetoothPairingHandler` (`electron.d.ts:12759`, `@platform win32,linux`), `select-hid-device` / `select-serial-port` / `select-usb-device` (`electron.d.ts:12124,12146,12174`), `select-bluetooth-device` (`electron.d.ts:16666`), [Security §4–5](https://www.electronjs.org/docs/latest/tutorial/security#5-handle-session-permission-requests-from-remote-content).
- **Current Gap in Ren:**
  - `app.enableSandbox()` is never called — `electron-playwright-mcp`'s `POST /window/create` (`../electron-playwright-mcp/src/electron/index.ts:237`) omits explicit `sandbox: true`.
  - `tabSession` (`persist:default`, `main.ts:1396-1410`) and all 4 surface sessions omit `setDevicePermissionHandler`, `setDisplayMediaRequestHandler`, `setUSBProtectedClassesHandler`, `setBluetoothPairingHandler`, and `select-*-device` cancellation — allowing untrusted websites to reach WebUSB/WebHID/WebSerial/WebBluetooth and `getDisplayMedia` prompts.
  - `defaultSession.setPermissionCheckHandler` (`main.ts:1299-1308`) ignores `details.isMainFrame` and `details.embeddingOrigin` (`electron.d.ts:21949-21970`), allowing a subframe with a matching/empty origin to pass checks.
  - `defaultSession.setPermissionRequestHandler` (`main.ts:1310-1337`): line `1315` skips origin validation when `details.requestingUrl` is empty; omits `details.isMainFrame`; lines `1330-1332` **ignore `ensureMacMediaAccess(...)` returning `granted: false` and call `callback(true)` unconditionally**.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (before app.whenReady)
  app.enableSandbox()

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
  app.on('web-contents-created', (_e, wc) => {
    wc.on('select-bluetooth-device', (event, _list, cb) => { event.preventDefault(); cb('') })
  })
  ```
  ```ts
  // electron/main.ts:1299-1337 (tighten defaultSession checks + honor macOS denial)
  win.webContents.session.setPermissionCheckHandler((webContents, permission, requestingOrigin, details) => {
    if (!webContents || webContents.id !== win.webContents.id || !details.isMainFrame) return false
    const devUrl = process.env['ELECTRON_RENDERER_URL']
    if (!matchesEntry(requestingOrigin, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) return false
    return allowedPermissions.has(permission)
  })
  // In setPermissionRequestHandler (line 1315): fail closed on missing requestingUrl or subframe
  const devUrl = process.env['ELECTRON_RENDERER_URL']
  if (!details.isMainFrame || !details.requestingUrl || !matchesEntry(details.requestingUrl, devUrl ? { url: devUrl } : { file: RENDERER_INDEX_PATH })) {
    callback(false); return
  }
  // In lines 1330-1332: honor macOS TCC result instead of unconditional callback(true)
  const micOk = !mediaTypes.includes('audio') || (await ensureMacMediaAccess('microphone')).granted
  const camOk = !mediaTypes.includes('video') || (await ensureMacMediaAccess('camera')).granted
  callback(micOk && camOk)
  ```
- **Exact LOC Required:** `+25 / ~5 / -2` (net `+23`). Cannot be shorter because Electron requires explicit handlers for *both* permission APIs, device permission checks, USB class protection, display media, Linux/Windows BT pairing, and all 4 `select-*` events (`electron.d.ts:12120-12176,12755-12925`).
- **Impact & Tradeoffs / Caveats:** Every future partition and all 4 helper surfaces automatically inherit deny-all device/media defaults (note: `tabSession` overrides `setPermissionCheckHandler`/`setPermissionRequestHandler` afterward to re-allow only `fullscreen` and `clipboard-sanitized-write`). Note on `details.isMainFrame`: verify embedded YouTube players in `ron://read` do not require `fullscreen` from a subframe (if needed, allow `permission === 'fullscreen'` only for YouTube embed origins). On `setSpellCheckerDictionaryDownloadURL` (`electron.d.ts:12884`): no-op on macOS; keep Chromium default unless hosting self-managed `.bdic` zips.

---

### 6. Isolate Untrusted-Tab DOM Scraping in Isolated JS World — **P1**

- **Native API & Docs Reference:** `webContents.executeJavaScriptInIsolatedWorld` (`electron.d.ts:17247`).
- **Current Gap in Ren:** `electron/main.ts` lines `495`, `2129`, `2144`, `2317`, `2320`, `2323`, `2352`, `2383`, and `2394` invoke `executeJavaScript(...)` in the **main JS world** of untrusted websites (whereas lines `250` and `280` already use world `1001`). A hostile webpage can override `Array.from`, `document.querySelectorAll`, `document.getElementById`, `window.getSelection`, or `matchMedia` to poison agent context (`tabs:get-context`, `browser:get-panel-context`, `browser:get-html`, `browser:get-text`) or spoof/break `ron-agent-cursor`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (helper + replace 9 main-world executeJavaScript calls at lines 495,2129,2144,2317,2320,2323,2352,2383,2394)
  const runInIsolatedWorld = (wc: Electron.WebContents, code: string): Promise<unknown> =>
    wc.executeJavaScriptInIsolatedWorld(1001, [{ code }])
  // Example call site (line 2317):
  pageText = String(await runInIsolatedWorld(webContents, 'document.body?.innerText ?? ""') ?? '')
  ```
- **Exact LOC Required:** `+3 / ~9 / -0` (net `+3`). Cannot be shorter because `executeJavaScriptInIsolatedWorld` wraps code in `[{ code }]` and requires a numeric `worldId` across all 9 untrusted-tab call sites.
- **Impact & Tradeoffs / Caveats:** Eliminates main-world JS prototype poisoning of agent DOM reads and cursor updates with zero DOM behavior change (`worldId: 1001` shares the DOM tree, matching `main.ts:250,280`). Note: `split-drop-surface.ts:435` intentionally stays in main world because it calls trusted `window.__setDropHud` inside a static CSP-locked surface.

---

### 7. Gate Unauthenticated `electron-playwright-mcp` & CDP Port `9222` in Packaged Builds — **P1**

- **Native API & Docs Reference:** `app.commandLine.appendSwitch` (`electron.d.ts:6958`).
- **Current Gap in Ren:** `electron/main.ts:137-143` unconditionally invokes `registerElectronPlaywrightMcp({ ..., requireApproval: false })` — even in packaged `Ren.app`. Verified in `../electron-playwright-mcp/src/electron/index.ts:148,179-188,226-246,943`:
  - All 3 servers (`127.0.0.1:3000`, `127.0.0.1:8931`, CDP `9222`) are **unauthenticated** with `requireApproval: false`.
  - `POST /window/create` (`index.ts:239-243`) calls `win.loadFile(resolve(body.file))` **before** `main.ts:1212-1230` destroys and adopts the stray window on `did-finish-load`.
  - CDP `9222` grants full `Runtime.evaluate` access to `mainWindow`'s privileged shell renderer; `remote-debugging-address` is not explicitly pinned to `127.0.0.1`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:137-143 (gate out of packaged desktop builds unless opted in or cloud browser)
  const ENABLE_MCP = !app.isPackaged || IS_CLOUD_BROWSER || process.env['RON_ENABLE_MCP'] === '1'
  if (ENABLE_MCP) app.commandLine.appendSwitch('remote-debugging-address', '127.0.0.1')
  const mcpPromise = ENABLE_MCP
    ? registerElectronPlaywrightMcp({
        electronPort: ELECTRON_PORT,
        playwrightPort: PLAYWRIGHT_PORT,
        remoteDebuggingPort: CDP_PORT,
        sessionPartition: SESSION_PARTITION,
        requireApproval: false,
      })
    : null
  ```
- **Exact LOC Required:** `+7 / ~1 / -0` (net `+7`). Cannot be shorter because both the `remote-debugging-address` loopback pin and the `app.isPackaged` / `IS_CLOUD_BROWSER` / opt-in gate must happen synchronously before `registerElectronPlaywrightMcp` appends `--remote-debugging-port`.
- **Impact & Tradeoffs / Caveats:** Leaves `npm run electron:dev` and the VPS `ron-browser.service` (`RON_CLOUD_BROWSER=1`) 100% unchanged while eliminating unauthenticated local CDP/MCP takeover in packaged desktop builds. Note: `main.ts:1234` already guards `mcpPromise?.catch(...)`.

---

### 8. Enable `asar: true` & Flip All 8 Electron 39 Security Fuses (`electronFuses`) — **P1**

- **Native API & Docs Reference:** `electron-builder` v26 `FuseOptionsV1` (`app-builder-lib/out/configuration.d.ts:475-525`), `@electron/fuses` `FuseV1Options` (`@electron/fuses/dist/config.d.ts:7-16`), [Fuses Tutorial](https://www.electronjs.org/docs/latest/tutorial/fuses).
- **Current Gap in Ren:** `electron-builder.config.js:28` sets `asar: false`, line `38` sets `hardenedRuntime: false`, and no `electronFuses` block is configured — leaving all 8 Electron 39 fuses at defaults (`RunAsNode: true`, `EnableCookieEncryption: false`, `EnableNodeOptionsEnvironmentVariable: true`, `EnableNodeCliInspectArguments: true`, `EnableEmbeddedAsarIntegrityValidation: false`, `OnlyLoadAppFromAsar: false`, `GrantFileProtocolExtraPrivileges: true`). Because line `32` registers `.html`/`.htm`/`.xhtml` file associations, `GrantFileProtocolExtraPrivileges: true` grants extra `file://` fetch/service-worker/cross-frame privileges to opened local HTML files even though Ren serves its UI over HTTP. *(Note: `WasmTrapHandlers` does not exist in Electron 39.8.10's `FuseV1Options` enum; only the 8 fuses below exist.)*
- **Native Implementation (Direct as Written):**
  ```js
  // electron-builder.config.js (replace line 28 `asar: false` and add `electronFuses`)
  asar: true,
  electronFuses: {
    runAsNode: false,
    enableCookieEncryption: true,
    enableNodeOptionsEnvironmentVariable: false,
    enableNodeCliInspectArguments: false,
    enableEmbeddedAsarIntegrityValidation: true,
    onlyLoadAppFromAsar: true,
    loadBrowserProcessSpecificV8Snapshot: false,
    grantFileProtocolExtraPrivileges: false,
  },
  ```
- **Exact LOC Required:** `+10 / ~1 / -0` (net `+10`). Cannot be shorter because `electron-builder` v26 exposes `electronFuses` natively (avoiding a fragile manual `afterPack` hook), and every fuse must be set explicitly to override Electron's insecure defaults.
- **Impact & Tradeoffs / Caveats:**
  - **One-way cookie transition:** Enabling `enableCookieEncryption` encrypts Chromium's on-disk cookie SQLite store via OS Keychain/DPAPI; disabling it later corrupts existing cookies (`configuration.d.ts:481`). `electron-playwright-mcp` reads cookies via `session.cookies` API, so it remains transparent.
  - **`asar: true` check:** `readFileSync`, `createReadStream`, `existsSync`, and `nativeImage.createFromPath` work transparently inside `app.asar` (and `electron-builder.config.js:27` does not bundle native `.node` addons in `files`).
  - **Signing:** `mac.identity: '-'` (`line 37`) is ad-hoc signed; for real Gatekeeper enforcement of flipped fuses on distributed builds, use a Developer ID cert and `hardenedRuntime: true`. Note: `runAsNode: false` disables `child_process.fork()` (Ren uses `spawn` on Python at `main.ts:1747`, unaffected).

---

### 9. Harden `serveRenderer()` Loopback HTTP Server — **P1**

- **Native API & Docs Reference:** Loopback renderer server (`electron/main.ts:1680-1714`) paired with `index.html:7` and [Security §7](https://www.electronjs.org/docs/latest/tutorial/security#7-define-a-content-security-policy).
- **Current Gap in Ren:**
  - `decodeURIComponent(...)` (`main.ts:1683`) has no `try/catch` — a single `GET /%E0%A4%A` throws an uncaught `URIError` in the HTTP request callback, crashing Electron main.
  - No `Host` header validation (DNS-rebinding exposure).
  - Serves `.map` source maps verbatim (`RENDERER_TYPES` line `1674`).
  - Sends no `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Cache-Control: no-store` (on HTML), or HTTP `Content-Security-Policy` (`frame-ancestors 'none'` cannot be set in `<meta>` tags).
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:1682-1691 (replace createServer callback body + bind port host validation)
  const server = createServer((request, response) => {
    const port = (server.address() as { port: number } | null)?.port
    const host = request.headers.host ?? ''
    if (host !== `localhost:${port}` && host !== `127.0.0.1:${port}`) { response.writeHead(403).end(); return }
    let pathname: string
    try { pathname = decodeURIComponent(new URL(request.url ?? '/', `http://${host}`).pathname) } catch { response.writeHead(400).end(); return }
    const file = normalize(join(root, pathname === '/' ? 'index.html' : pathname))
    if (extname(file) === '.map' || !file.startsWith(root + sep) || !existsSync(file) || !statSync(file).isFile()) { response.writeHead(404).end(); return }
    const headers: Record<string, string> = {
      'Content-Type': RENDERER_TYPES[extname(file)] ?? 'application/octet-stream',
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'strict-origin-when-cross-origin',
    }
    if (extname(file) === '.html') { headers['Cache-Control'] = 'no-store'; headers['X-Frame-Options'] = 'DENY' }
    response.writeHead(200, headers)
    createReadStream(file).pipe(response)
  })
  ```
- **Exact LOC Required:** `+12 / ~2 / -0` (net `+12` — 12 added/rewritten lines across `serveRenderer`, modifying `request.url` parsing and `writeHead`). Cannot be shorter without dropping one of `Host` check, `try/catch` URI decoding, `.map` blocking, or response security headers.
- **Impact & Tradeoffs / Caveats:** Preserves the exact `http://localhost:5173` origin so `localStorage` and backend CORS stay unbroken. Also check `server.listen(port, 'localhost')` (`main.ts:1708`): on dual-stack hosts, pin `'127.0.0.1'` only if verifying macOS `localhost` resolves IPv4 consistently (IPv6 `::1` clients wouldn't hit `127.0.0.1`).

---

### 10. Harden `mcp-app-sandbox.ts` (`frame-ancestors`, Origin Lock, CSP & `sandbox` Allowlist) — **P1**

- **Native API & Docs Reference:** Two-origin sandbox server (`electron/mcp-app-sandbox.ts`) loaded by `src/components/agent-panel/McpAppView.tsx:142-162` and `electron/main.ts:1839-1847`.
- **Current Gap in Ren:**
  - `ALLOWED_REFERRER_RE` (`mcp-app-sandbox.ts:20`) accepts *any* `localhost`/`127.0.0.1` port/origin.
  - `buildMcpAppCspHeader` (`30-51`) omits `frame-ancestors`, so arbitrary web pages opened in tabs (or other local apps) can iframe `http://127.0.0.1:8935/sandbox.html?csp=...`.
  - `sanitizeCspDomains` (`22-28`) only strips `[;\r\n'"\s]`, letting `?csp={"resourceDomains":["*"],"connectDomains":["*"],"frameDomains":["*"]}` inject wildcards, `data:`, or `http:`.
  - `postTargetOrigin = "*"` (`line 78`) when `allowFileHost` is true and referrer is missing; `inner.setAttribute("sandbox", params.sandbox)` (`line 124`) accepts arbitrary tokens including `allow-top-navigation` and `allow-popups-to-escape-sandbox`; `inner.contentWindow.postMessage(data, "*")` (`line 141`) broadcasts to any origin if navigated.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/mcp-app-sandbox.ts:22-28 & 48 (strict origin sanitizer + frame-ancestors)
  const ALLOWED_SANDBOX_TOKENS = new Set(['allow-scripts', 'allow-same-origin', 'allow-forms', 'allow-popups', 'allow-downloads'])

  export function sanitizeCspDomains(domains: unknown): string[] {
    if (!Array.isArray(domains)) return []
    return domains.filter((entry): entry is string => {
      if (typeof entry !== 'string' || entry.includes('*') || /[;\r\n'"\s]/.test(entry)) return false
      try {
        const u = new URL(entry)
        return u.protocol === 'https:' || (u.protocol === 'http:' && (u.hostname === '127.0.0.1' || u.hostname === 'localhost'))
      } catch { return false }
    })
  }
  // In buildMcpAppCspHeader(csp, hostOrigin): add directive:
  `frame-ancestors ${hostOrigin}`
  // In buildSandboxHtml (replace lines 77-87): require exact hostOrigin (no `*` postTargetOrigin)
  var expectedHostOrigin = ${JSON.stringify(hostOrigin)};
  var postTargetOrigin = expectedHostOrigin;
  if (document.referrer && new URL(document.referrer).origin !== expectedHostOrigin) {
    throw new Error("Embedding origin not allowed: " + document.referrer);
  }
  // In buildSandboxHtml (replace line 124): filter sandbox tokens
  if (typeof params.sandbox === "string") {
    var safe = params.sandbox.split(/\s+/).filter(function (t) { return ${JSON.stringify([...ALLOWED_SANDBOX_TOKENS])}.indexOf(t) !== -1; });
    if (safe.length) inner.setAttribute("sandbox", safe.join(" "));
  }
  // electron/main.ts:1841 (pass exact renderer origin):
  const hostOrigin = process.env['ELECTRON_RENDERER_URL'] ? new URL(process.env['ELECTRON_RENDERER_URL']).origin : 'http://localhost:5173'
  mcpAppSandboxPromise = startMcpAppSandboxServer({ allowedHostOrigin: hostOrigin }).then(...)
  ```
- **Exact LOC Required:** `+16 / ~10 / -2` (net `+14`). Cannot be shorter because URL parsing in `sanitizeCspDomains`, `frame-ancestors`, exact `expectedHostOrigin`, and token allowlisting each close an independent bypass vector.
- **Impact & Tradeoffs / Caveats:** Works seamlessly with #3 (which stops `defaultSession` from stripping `frame-ancestors` on `127.0.0.1`). Note: verify existing `src/lib/mcp-app.test.ts` expectations if tests pass wildcard domains or omit `allowedHostOrigin` (default `allowedHostOrigin` to `http://localhost:5173` when omitted).

---

### 11. `safeStorage`-Backed Encrypted Token Store (Replacing Plaintext Supabase `localStorage`) — **P1**

- **Native API & Docs Reference:** `safeStorage` (`electron.d.ts:11467-11521`: `isEncryptionAvailable()` at `11513`, `encryptString()` at `11483`, `decryptString()` at `11477`, `getSelectedStorageBackend()` at `11505`), [safeStorage API](https://www.electronjs.org/docs/latest/api/safe-storage). *(Version check: `encryptStringAsync` / `decryptStringAsync` / `isAsyncEncryptionAvailable` do **not** exist in Electron 39.8.10 `electron.d.ts`.)*
- **Current Gap in Ren:**
  - `src/api/supabase.ts:60-67` sets `persistSession: true` with no custom `storage` adapter, persisting Supabase `access_token` and `refresh_token` in plaintext Chromium `localStorage` (readable on disk and trivially exfiltrated by any shell XSS).
  - `electron/main.ts:1735-1740,1859-1861` reads `REN_HUB_TOKEN` in plaintext from `<renRepo>/.env` and sets `ren_token` (`sameSite: 'no_restriction'`) in `session.defaultSession`, which is shared with `quickAgentWindow` and third-party iframes inside `mainWindow`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (add safeStorage IPC store; restrict keys to allowlisted prefixes)
  import { safeStorage } from 'electron'
  import { writeFileSync } from 'node:fs'
  const SECRETS_FILE = join(app.getPath('userData'), 'secrets.enc.json')
  const ALLOWED_SECRET_KEY = /^sb-[a-z0-9-]+-auth-token$/
  const readSecrets = (): Record<string, string> => {
    try { return JSON.parse(readFileSync(SECRETS_FILE, 'utf8')) as Record<string, string> } catch { return {} }
  }
  const writeSecrets = (data: Record<string, string>) => writeFileSync(SECRETS_FILE, JSON.stringify(data), { mode: 0o600 })

  ipcMain.handle('secrets:get', (event, key: unknown) => {
    if (!validateIpcSender(event.senderFrame) || typeof key !== 'string' || !ALLOWED_SECRET_KEY.test(key)) return null
    const encoded = readSecrets()[key]
    if (!encoded || !safeStorage.isEncryptionAvailable()) return null
    try { return safeStorage.decryptString(Buffer.from(encoded, 'base64')) } catch { return null }
  })
  ipcMain.handle('secrets:set', (event, key: unknown, value: unknown) => {
    if (!validateIpcSender(event.senderFrame) || typeof key !== 'string' || !ALLOWED_SECRET_KEY.test(key) || typeof value !== 'string') return false
    if (!safeStorage.isEncryptionAvailable()) return false
    writeSecrets({ ...readSecrets(), [key]: safeStorage.encryptString(value).toString('base64') })
    return true
  })
  ipcMain.handle('secrets:remove', (event, key: unknown) => {
    if (!validateIpcSender(event.senderFrame) || typeof key !== 'string' || !ALLOWED_SECRET_KEY.test(key)) return false
    const next = readSecrets(); delete next[key]; writeSecrets(next); return true
  })
  // electron/preload.ts (inside electronAPI)
  secrets: {
    get: (key: string): Promise<string | null> => ipcRenderer.invoke('secrets:get', key),
    set: (key: string, value: string): Promise<boolean> => ipcRenderer.invoke('secrets:set', key, value),
    remove: (key: string): Promise<boolean> => ipcRenderer.invoke('secrets:remove', key),
  },
  // src/api/supabase.ts (inside createClient auth options at line 61)
  storage: window.electron?.secrets ? {
    getItem: (k: string) => window.electron!.secrets.get(k),
    setItem: async (k: string, v: string) => { await window.electron!.secrets.set(k, v) },
    removeItem: async (k: string) => { await window.electron!.secrets.remove(k) },
  } : undefined,
  ```
- **Exact LOC Required:** `+34 / ~1 / -0` (net `+34`). Cannot be shorter because Electron 39 `safeStorage` requires main-process IPC gating, key allowlisting, `0o600` persistence, base64 encoding, and availability/decrypt-error handling alongside the Supabase storage adapter.
- **Impact & Tradeoffs / Caveats:**
  - **Linux headless caveat:** `safeStorage.isEncryptionAvailable()` returns `false` without a keyring; check `safeStorage.getSelectedStorageBackend() === 'basic_text'` (`electron.d.ts:11505`) before trusting Linux encryption (do not call `setUsePlainTextEncryption(true)`).
  - **Existing sessions:** One-time sign-in required after rollout unless migrating `localStorage['sb-*-auth-token']` once on startup.
  - **`ren_token` `sameSite`:** Line `1860` intentionally uses `sameSite: 'no_restriction'` because `http://localhost:5173` is cross-site to the HTTPS VPS `REN_SERVER` (`credentials: 'include'`); keep `no_restriction` until same-site/Bearer auth replaces it, relying on #8 (`enableCookieEncryption: true`) for at-rest protection.

---

### 12. Harden `webPreferences` (`safeDialogs`, Shell `plugins`) & `quickAgentWindow` Preload — **P2**

- **Native API & Docs Reference:** `WebPreferences.safeDialogs` (`electron.d.ts:18528`), `WebPreferences.plugins` (`electron.d.ts:18515`), `WebPreferences.preload` (`electron.d.ts:18523`).
- **Current Gap in Ren:**
  - `TabsManager.ensureView` (`electron/main.ts:806-812`) omits `safeDialogs: true`, letting hostile web tabs lock users in consecutive `alert()`/`confirm()` loops.
  - `mainWindow` (`electron/main.ts:1263`) enables `plugins: true` on the privileged chrome window solely for PDF embeds (`main.ts:1262` comment).
  - `quickAgentWindow` (`electron/main.ts:1531`) loads the full `preload.js` (exposing 52 IPC endpoints) even though `src/QuickAgent.tsx` (standalone mount at `src/main.tsx:13`) only calls `quickAgent.{hide,onShown,send}`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/quick-agent-preload.ts (new file, matching repair-surface-preload.ts pattern)
  import { contextBridge, ipcRenderer } from 'electron'

  contextBridge.exposeInMainWorld('electron', {
    quickAgent: {
      send: (request: unknown): Promise<void> => ipcRenderer.invoke('quick-agent:send', request),
      hide: () => ipcRenderer.send('quick-agent:hide'),
      onShown: (callback: () => void) => {
        const handler = () => callback()
        ipcRenderer.on('quick-agent:shown', handler)
        return () => ipcRenderer.removeListener('quick-agent:shown', handler)
      },
    },
  })
  // electron.vite.config.ts (add entry under preload.build.rollupOptions.input):
  'quick-agent-preload': resolve(__dirname, 'electron/quick-agent-preload.ts'),
  // electron/main.ts:
  //   TabsManager.ensureView (line 811): add `safeDialogs: true,`
  //   mainWindow (line 1263): remove `plugins: true` (render PDFs in external tab view instead)
  //   quickAgentWindow (line 1531): change `preload.js` -> `'quick-agent-preload.js'`
  ```
- **Exact LOC Required:** `+13 / ~2 / -1` (net `+12`). Cannot be shorter because isolating `quickAgentWindow`'s `contextBridge` surface requires a dedicated preload build entry matching the existing `repair-surface-preload.ts` / `context-surface-preload.ts` architecture.
- **Impact & Tradeoffs / Caveats:** Removes 49 unused IPC methods from `quickAgentWindow` (defense in depth alongside #1), mitigates tab dialog-flooding DoS, and removes PPAPI/internal plugin surface from `mainWindow`. **Caveat:** verify whether PDF embed blocks in `ron://read` or issue attachments must render inline inside `mainWindow` — if required, keep `plugins: true` only on a sandboxed PDF viewer `WebContentsView` without `preload.js`.

---

### 13. Harden `auth:oauth-redirect` Listener & `shell.openExternal` Allowlist — **P2**

- **Native API & Docs Reference:** `shell.openExternal` (`electron.d.ts:13152`), [Security §15](https://www.electronjs.org/docs/latest/tutorial/security#15-do-not-use-shellopenexternal-with-untrusted-content).
- **Current Gap in Ren:**
  - `auth:oauth-redirect` (`electron/main.ts:1905-1932`): line `1909` calls `new URL(request.url ?? '/', \`http://${request.headers.host}\`)` without `try/catch` or `Host` validation (malformed `Host` crashes Electron main); server never times out if user abandons login; omits `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, and `Referrer-Policy: no-referrer`.
  - `media:open-settings` (`electron/main.ts:2485-2493`) does not validate `kind === 'microphone' || kind === 'camera'` (unlike `media:ensure-access:2479`), silently defaulting invalid input to Microphone; no centralized `safeOpenExternal` allowlist wraps `shell.openExternal` calls (`1594`, `2489`).
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (centralized shell.openExternal guard + media:open-settings validation)
  const ALLOWED_MAC_PANES = new Set(['Privacy_ScreenCapture', 'Privacy_Camera', 'Privacy_Microphone'])
  async function safeOpenExternal(rawUrl: string): Promise<boolean> {
    try {
      const parsed = new URL(rawUrl)
      if (parsed.protocol === 'x-apple.systempreferences:') {
        if (process.platform !== 'darwin' || parsed.pathname !== 'com.apple.preference.security' || !ALLOWED_MAC_PANES.has(parsed.search.slice(1))) return false
        await shell.openExternal(parsed.href); return true
      }
      if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') return false
      await shell.openExternal(parsed.href); return true
    } catch { return false }
  }
  // In media:open-settings (line 2486): reject unknown kind + call safeOpenExternal
  if (!validateIpcSender(event.senderFrame) || (kind !== 'microphone' && kind !== 'camera')) return false
  return safeOpenExternal(`x-apple.systempreferences:com.apple.preference.security?${kind === 'camera' ? 'Privacy_Camera' : 'Privacy_Microphone'}`)
  // In auth:oauth-redirect (lines 1909-1915, plus 3-min TTL matching authStore OAUTH_TIMEOUT):
  const port = (server.address() as { port: number } | null)?.port
  if (request.headers.host !== `127.0.0.1:${port}`) { response.writeHead(403).end(); return }
  let callback: URL; try { callback = new URL(request.url ?? '/', `http://127.0.0.1:${port}`) } catch { response.writeHead(400).end(); return }
  response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer' })
  // After oauthServer = server (line 1928):
  setTimeout(() => { if (oauthServer === server) { server.close(); oauthServer = null } }, 180_000).unref()
  ```
- **Exact LOC Required:** `+14 / ~4 / -1` (net `+13`). Cannot be shorter because `Host` check, `try/catch` URL parsing, security headers, 3-minute auto-close timer, and strict scheme/pane allowlisting cover distinct failure modes.
- **Impact & Tradeoffs / Caveats:** Zero UX change (3-minute TTL matches `authStore.loginWithOAuth`'s `OAUTH_TIMEOUT` noted in `AGENTS.md`). Any future `shell.openExternal` caller automatically inherits protocol/pane allowlisting.

---

### 14. Migrate Packaged Renderer from HTTP `localhost:5173` to `protocol.handle('ron-app', ...)` — **P2**

- **Native API & Docs Reference:** `protocol.registerSchemesAsPrivileged` (`electron.d.ts:11172`), `protocol.handle` (`electron.d.ts:11031`), `CustomScheme` (`electron.d.ts:7328`), `Privileges` (`electron.d.ts:22121`), [Security §18](https://www.electronjs.org/docs/latest/tutorial/security#18-avoid-usage-of-the-file-protocol-and-prefer-usage-of-custom-protocols).
- **Current Gap in Ren:** `serveRenderer()` (`electron/main.ts:1680-1714`) binds a plaintext HTTP server on `localhost:5173` in packaged builds, exposing bundled renderer assets to any local process or browser tab. Because `electron-builder.config.js:32` enables `file://` association, pairing a custom scheme with `grantFileProtocolExtraPrivileges: false` (#8) eliminates both the open TCP listener and `file://` renderer fallbacks.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts (before app.whenReady — replaces serveRenderer() once CORS & localStorage migration land)
  import { net, protocol } from 'electron'
  const APP_ORIGIN = 'ron-app://shell'
  protocol.registerSchemesAsPrivileged([{
    scheme: 'ron-app',
    privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true },
  }])
  // Inside app.whenReady() when app.isPackaged:
  protocol.handle('ron-app', (request) => {
    const root = normalize(join(__dirname, '../renderer'))
    const { pathname } = new URL(request.url)
    const file = normalize(join(root, pathname === '/' ? 'index.html' : pathname))
    if (extname(file) === '.map' || !file.startsWith(root + sep)) return new Response('Not Found', { status: 404 })
    return net.fetch(pathToFileURL(file).href)
  })
  process.env['ELECTRON_RENDERER_URL'] = APP_ORIGIN
  ```
- **Exact LOC Required:** `+18 / ~2 / -2` (net `+16` for registration/handler; net `-19` once `serveRenderer()` lines `1680-1714` are removed). Cannot be shorter because `standard`, `secure`, `supportFetchAPI`, `corsEnabled`, and `stream` privileges must be declared before `app.whenReady`, and `path` traversal + `.map` checks remain mandatory inside `protocol.handle`.
- **Impact & Tradeoffs / Caveats:** **Breaking migration — keep as P2.** As `main.ts:1668-1670` documents, moving from `http://localhost:5173` to `ron-app://shell` changes the web origin, which (a) resets renderer `localStorage` unless migrated once, (b) requires adding `ron-app://shell` to FastAPI CORS allowlists (`agent/api/main.py`) and `mcp-app-sandbox.ts`'s `allowedHostOrigin` (#10), and (c) requires updating `mainWindow.loadURL` when `app.isPackaged`. Do **#9** immediately and schedule **#14** alongside a CORS/storage migration release.

---

## Total LOC Rollup

| Scope | Items | Added | Modified | Removed | Net Delta |
|---|---|---|---|---|---|
| **P0 only** | #1–#5 | `+73` | `~35` | `-8` | **`+65`** |
| **P0 + P1** | #1–#11 | `+155` | `~59` | `-10` | **`+145`** |
| **All items (P0 + P1 + P2)** | #1–#14 | `+200` | `~67` | `-14` | **`+186`** |

*Note: #14 replaces `serveRenderer()` (`35` lines at `electron/main.ts:1680-1714`) and #3's optional full removal drops `29` lines (`main.ts:1359-1365,1370-1392`), so end-state net delta after migrating `EmbedTabs`/`SitePreviewModal` and `serveRenderer()` drops to **`+122` LOC** across the entire Electron main/preload layer.*
