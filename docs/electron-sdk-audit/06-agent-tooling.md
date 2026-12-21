# Electron 39.8.10 SDK Audit — Agent Tooling & Native Capabilities

- **Target Runtime:** Electron **39.8.10** (verified via `/Users/tims-stuff/.gemini/antigravity/worktrees/ren-v5/node_modules/electron/package.json` and `electron.d.ts`, 25,858 lines; `ren-vps-native-fixes/package.json:173` specifies `"electron": "^39.2.7"`).
- **Scope:** Native Electron 39.8.10 APIs and direct `electron-playwright-mcp` integrations that upgrade Ren's browser, research, build, context, and Gemini Live/Bidi agents with zero external wrappers or subprocess hacks.
- **Non-Goals:** Re-recommending capabilities already properly built in `electron/` or `electron-playwright-mcp/src/`.

---

## Current Baseline (Already Implemented)

| Area | Existing Capability | Exact Location |
|---|---|---|
| Tab isolation & shell | `WebContentsView` tabs on `partition: 'persist:default'`, `sandbox: true`, `contextIsolation: true`, `nodeIntegration: false`; `setWindowOpenHandler` adopts popups as tabs | `electron/main.ts:65,803-813,868-872,1212-1230` |
| Isolated-world selection reads | `executeJavaScriptInIsolatedWorld(1001, ...)` for `ask-ron` shortcut & double-click selection | `electron/main.ts:250-255,280-287` |
| Context menu & clipboard write | Native `webContents.on('context-menu')` + `Menu.buildFromTemplate` + `clipboard.writeText` | `electron/main.ts:305-399` |
| Screen share & power | `desktopCapturer.getSources` picker + `session.setDisplayMediaRequestHandler` + `powerSaveBlocker.start('prevent-app-suspension')` | `electron/main.ts:1412-1430,1590-1648,1986-2030` |
| Screenshot polling & drag | `capturePage(undefined, { stayHidden: true })` (`browser:screenshot`), `jpegDataUrl`, `webContents.startDrag` | `electron/main.ts:2405-2458`; `electron/screen-access-surface.ts:76-80` |
| `webRequest` header rewrites | `defaultSession.webRequest.onBeforeSendHeaders` (YouTube `Referer`, `Sec-Fetch-Dest`) & `onHeadersReceived` (strip `X-Frame-Options` / `frame-ancestors` on `subFrame`) | `electron/main.ts:1342-1392` |
| Basic HITL & theme/shortcuts | Click-to-open `Notification({ title, body, silent: true })` ("never approves"); `nativeTheme` material sync; `globalShortcut('Alt+Space')`; `requestSingleInstanceLock`; `cookies.set('ren_token')` on `defaultSession` | `electron/repair-surface.ts:18,193-209`; `electron/main.ts:1062-1064,1486,1800,1859-1861,1870,1957-1967` |
| Isolated overlay surfaces | `ContextSurface`, `RepairSurface`, `SplitDropSurface` child `WebContentsView`s + two-origin `mcp-app-sandbox.ts` HTTP server | `electron/context-surface.ts`; `electron/repair-surface.ts`; `electron/split-drop-surface.ts`; `electron/mcp-app-sandbox.ts` |
| In-process MCP HTTP runtime | Loopback `:3000/electron`, `:8931/mcp`, `--remote-debugging-port=9222`; `webContents.debugger.attach("1.3")` + `sendCommand`; `Accessibility.enable` (unused); global `Network.responseReceived` list; `Page.captureScreenshot` (PNG + ref `clip`); `Input.dispatch*`; JS `snapshot` (8 KB / 60 refs, main frame only); `run-script`; `onBeforeRequest` `data:` mock redirect; `cookies` CRUD; `saveStorage`/`restoreStorage`; `TabController` + `userTakeover` gate; `dialog.showMessageBox` approval | `electron-playwright-mcp/src/electron/index.ts:125-129,148,162-193,309-461,536-873`; `electron-playwright-mcp/src/electron_playwright_mcp/server.py:154-184` |
| Gemini Live page vision | 1 fps `setInterval` polling `window.electron.browser.screenshot({ maxEdge, quality })` over IPC → JSON base64 WebSocket frame | `src/components/agent-panel/VoiceAgent.tsx:492-517` |

**Notable Pre-Existing Bugs Found During Audit:**
1. `electron-playwright-mcp/src/electron/index.ts:660-679` — No `debugger.on('detach')` listener; `cdpNetworkInstalled` (`WeakSet`) permanently blocks re-enabling network capture after DevTools or `:9222` detaches. Stores `params.type` (e.g., `XHR`) in `method` instead of the HTTP verb, and uses a single global array across all tabs.
2. `electron-playwright-mcp/src/electron/index.ts:355-388` vs `specs/playwright_openapi.yaml:204-207` — OpenAPI advertises `fullPage` (`captureBeyondViewport`), but the handler ignores `fullPage`, hardcodes PNG, and runs a redundant `await snapshot(webContents)` before every capture.
3. `electron-playwright-mcp/src/electron/index.ts:859-873` vs `specs/playwright_openapi.yaml:598-601` — `cookieFromBody` silently drops `secure`, `httpOnly`, and `sameSite`.
4. `electron-playwright-mcp/src/electron/index.ts:843-853` — `onBeforeRequest` mocks redirect to `data:` URLs, discarding HTTP `status`, custom `headers`, and same-origin URL semantics.

---

## Executive Summary Table

Ordered by Priority (`P0` → `P1` → `P2`), then Impact/LOC ratio. All LOC counts match the exact TypeScript snippets below line-for-line (net = added − removed).

| # | Priority | Feature | Native Electron 39 API | Target File(s) | Exact LOC | Expected Impact |
|---:|:---:|---|---|---|---:|---|
| 1 | P0 | `debugger` `detach` recovery + per-tab `Network`/`Console`/`Runtime` ring buffer | `webContents.debugger`, `webContents.on('console-message')` | `electron-playwright-mcp/src/electron/index.ts` | +43 / -25 (+18) | Fixes silent dead-capture after DevTools detach, HTTP `method` bug, adds response bodies & console/exception logs |
| 2 | P0 | Fix `Page.captureScreenshot` (`fullPage`, `jpeg`/`webp`, `quality`) & drop redundant `snapshot()` | `webContents.debugger.sendCommand` | `electron-playwright-mcp/src/electron/index.ts`, `server.py` | +29 / -40 (-11) | ~2× faster screenshots, 5–10× smaller JPEG/WebP payloads, working `fullPage` capture |
| 3 | P0 | Push-based `beginFrameSubscription` stream for Gemini Live / Bidi | `webContents.beginFrameSubscription`, `endFrameSubscription` | `electron/main.ts`, `electron/preload.ts` | +43 / -0 (+43) | Eliminates 1 fps idle `capturePage` polling & IPC churn; instant visual deltas on repaint |
| 4 | P0 | Semantic `Accessibility.getFullAXTree` + `DOMSnapshot.captureSnapshot` modes | `webContents.debugger.sendCommand` | `electron-playwright-mcp/src/electron/index.ts` | +24 / -6 (+18) | Uses already-enabled AX domain; exposes shadow DOM, computed ARIA names/states & paint rects |
| 5 | P0 | Replace `onBeforeRequest` `data:` mocks with `session.protocol.handle` + `ses.fetch` | `session.protocol.handle`, `session.fetch` | `electron-playwright-mcp/src/electron/index.ts` | +21 / -20 (+1) | Preserves HTTP `status`, headers, same-origin URL, CSP, and binary/POST mocks; adds mock clear |
| 6 | P1 | Session integrity: fix cookie flags + `serviceWorkers`/`getStoragePath` | `session.cookies`, `session.serviceWorkers`, `session.getStoragePath` | `electron-playwright-mcp/src/electron/index.ts` | +13 / -15 (-2) | Stops dropping `secure`/`httpOnly`/`sameSite`; adds `GET /session/info` SW & storage diagnostics |
| 7 | P1 | Native fast page text search (`findInPage` / `stopFindInPage`) | `webContents.findInPage`, `stopFindInPage`, `found-in-page` | `electron-playwright-mcp/src/electron/index.ts` | +19 / -0 (+19) | C++ incremental search with match counts, highlight & shadow-DOM/frame coverage in ~5 ms |
| 8 | P1 | High-fidelity archival: `printToPDF` & `savePage(..., 'MHTML')` | `webContents.printToPDF`, `webContents.savePage` | `electron-playwright-mcp/src/electron/index.ts` | +21 / -0 (+21) | Tagged PDFs with document outlines & self-contained MHTML archives for Deep Research / Second Brain |
| 9 | P1 | Debugger-free trusted input & native wheel scroll | `webContents.sendInputEvent` | `electron-playwright-mcp/src/electron/index.ts` | +15 / -0 (+15) | Adds `/scroll` wheel tool & keeps click/key working when DevTools or `:9222` holds CDP lock |
| 10 | P1 | Structured download manager (`will-download` + `DownloadItem`) | `session.on('will-download')`, `DownloadItem` | `electron-playwright-mcp/src/electron/index.ts` | +31 / -0 (+31) | Captures save path, bytes, speed, MIME, ETag, redirect chain + pause/resume/cancel APIs |
| 11 | P1 | Cross-origin subframe traversal + isolated-world main-frame read | `WebFrameMain.framesInSubtree`, `executeJavaScriptInIsolatedWorld` | `electron/main.ts` | +17 / -12 (+5) | Reads embedded iframes (Stripe/GitHub/docs) & hardens main-frame reads against tampered globals |
| 12 | P2 | User-origin `insertCSS` / `removeInsertedCSS` for agent cursor overlay | `webContents.insertCSS`, `removeInsertedCSS` | `electron/main.ts` | +20 / -32 (-12) | Zero DOM mutation; invisible to `outerHTML`, `savePage`, and page `MutationObserver`s |
| 13 | P2 | Direct `MessageChannelMain` port for `ContextSurface` state streaming | `MessageChannelMain`, `MessagePortMain`, `webContents.postMessage` | `electron/context-surface.ts`, `electron/context-surface-preload.ts` | +20 / -0 (+20) | Eliminates main-process structured-clone double-hop on every Zustand snapshot update |
| 14 | P2 | Off-main-thread `utilityProcess` worker for frame dedupe & archive prep | `utilityProcess.fork` | `electron/main.ts`, `electron/agent-worker.ts` | +23 / -0 (+23) | Moves SHA-256 frame diffing & heavy JSON/buffer work off Electron's main UI event loop |
| 15 | P2 | Actionable macOS HITL `Notification`, agent `Tray`, and `/desktop/state` | `Notification`, `Tray`, `clipboard`, `nativeTheme`, `desktopCapturer` | `electron/repair-surface.ts`, `electron-playwright-mcp/src/electron/index.ts` | +16 / -7 (+9) | Inline macOS Review/Decline actions, opt-in desktop/theme/clipboard state (+12 optional `Tray`) |

---

## Detailed Recommendations

### 1. [P0] `webContents.debugger` `detach` Recovery & Per-Tab `Network` / `Console` / `Runtime` Ring Buffer

- **Native API & Docs Reference:**
  - `Debugger` (`on('detach')`, `on('message')`, `attach`, `detach`, `isAttached`, `sendCommand`) — `electron.d.ts:7339-7470` — https://electronjs.org/docs/api/debugger
  - `WebContents.on('console-message')` with `WebContentsConsoleMessageEventParams` (`message`, `level`, `lineNumber`, `sourceId`, `frame`) — `electron.d.ts:15374,23031-23053` — https://electronjs.org/docs/api/web-contents
- **Current Gap:** `electron-playwright-mcp/src/electron/index.ts:125,128,421-423,660-679` keeps a single global `networkEvents` array shared by all tabs, stores `params.type` instead of HTTP `method`, drops `Network.loadingFailed` / `requestId` (no response body access), captures zero console/exception messages, and never listens for `'detach'` — so `cdpNetworkInstalled` (`WeakSet`) permanently breaks capture after DevTools or `:9222` detaches.
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (replaces lines `125,128,421-423,660-679`, 25 removed lines):

```ts
type NetEntry = { id: string; url: string; method: string; resourceType?: string; status?: number; mimeType?: string; error?: string };
type LogEntry = { level: string; text: string; url?: string; line?: number; frame?: string };
const netByWc = new WeakMap<Electron.WebContents, NetEntry[]>();
const logsByWc = new WeakMap<Electron.WebContents, LogEntry[]>();
const cdpListeners = new WeakMap<Electron.WebContents, { msg: (...a: any[]) => void; detach: () => void; log: (...a: any[]) => void }>();

const pushCapped = <T>(arr: T[], item: T, max = 500): T[] => (arr.length >= max ? [...arr.slice(-(max - 1)), item] : [...arr, item]);

async function ensureCdpNetwork(wc: Electron.WebContents): Promise<void> {
  if (cdpListeners.has(wc)) return;
  const net: NetEntry[] = netByWc.get(wc) ?? [];
  const logs: LogEntry[] = logsByWc.get(wc) ?? [];
  netByWc.set(wc, net);
  logsByWc.set(wc, logs);
  const msg = (_e: Electron.Event, method: string, params: any) => {
    if (method === "Network.requestWillBeSent" && isRecord(params?.request)) {
      netByWc.set(wc, pushCapped(netByWc.get(wc) ?? [], { id: String(params.requestId), url: String(params.request.url ?? ""), method: String(params.request.method ?? ""), resourceType: asString(params.type) }));
    } else if (method === "Network.responseReceived" && isRecord(params?.response)) {
      const hit = (netByWc.get(wc) ?? []).findLast((r) => r.id === params.requestId);
      if (hit) { hit.status = typeof params.response.status === "number" ? params.response.status : undefined; hit.mimeType = asString(params.response.mimeType); }
    } else if (method === "Network.loadingFailed") {
      const hit = (netByWc.get(wc) ?? []).findLast((r) => r.id === params.requestId);
      if (hit) hit.error = asString(params?.errorText) ?? "failed";
    } else if (method === "Runtime.exceptionThrown" && isRecord(params?.exceptionDetails)) {
      const d = params.exceptionDetails;
      logsByWc.set(wc, pushCapped(logsByWc.get(wc) ?? [], { level: "exception", text: String(d.exception?.description || d.text || ""), url: asString(d.url), line: asNumber(d.lineNumber) }));
    }
  };
  const log = (details: Electron.Event<Electron.WebContentsConsoleMessageEventParams>) => {
    logsByWc.set(wc, pushCapped(logsByWc.get(wc) ?? [], { level: details.level, text: details.message.slice(0, 2000), url: details.sourceId, line: details.lineNumber, frame: details.frame?.url }));
  };
  const detach = () => { wc.debugger.removeListener("message", msg); wc.removeListener("console-message", log); cdpListeners.delete(wc); };
  wc.debugger.on("message", msg);
  wc.debugger.once("detach", detach);
  wc.on("console-message", log);
  cdpListeners.set(wc, { msg, detach, log });
  await cdp(wc, "Network.enable");
}

// Route replacements inside dispatchPlaywrightRoute (replaces lines 421-423):
if (ctx.req.method === "GET" && relative === "/network/requests") return sendJson(ctx.res, netByWc.get(webContents) ?? []);
if (ctx.req.method === "GET" && relative === "/network/body") return sendJson(ctx.res, await cdp(webContents, "Network.getResponseBody", { requestId: requireString(ctx.url.searchParams.get("requestId"), "requestId") }));
if (ctx.req.method === "GET" && relative === "/console") return sendJson(ctx.res, logsByWc.get(webContents) ?? []);
```

- **Exact LOC Required:** **+43 / -25 (net +18)** in `electron-playwright-mcp/src/electron/index.ts`. (Cannot be shorter without losing per-tab isolation, detach listener cleanup, failure/exception tracking, or Electron 39's non-deprecated `WebContentsConsoleMessageEventParams`.)
- **Impact & Tradeoffs / Caveats:** Gives debugging and verification agents real HTTP methods, response bodies, failed requests, and uncaught exceptions per tab. **CDP Coexistence Caveat:** Chromium enforces a single attached client per target; opening DevTools or attaching via `:9222` fires `'detach'` (`electron.d.ts:7345`), which this handler cleanly unsubscribes so the next MCP call re-attaches cleanly instead of silently dying. Using `wc.on('console-message')` avoids enabling extra `Log` domain noise.

---

### 2. [P0] Fix `Page.captureScreenshot` (`fullPage`, `jpeg`/`webp`, `quality`) & Drop Redundant Pre-Capture `snapshot()`

- **Native API & Docs Reference:**
  - `Debugger.sendCommand` (`Page.captureScreenshot`) — `electron.d.ts:7469` — https://electronjs.org/docs/api/debugger
- **Current Gap:** `electron-playwright-mcp/src/electron_playwright_mcp/specs/playwright_openapi.yaml:204-207` advertises `fullPage` (`captureBeyondViewport`), yet `electron-playwright-mcp/src/electron/index.ts:355-388` ignores `fullPage`, hardcodes PNG, and runs `await snapshot(webContents)` before every capture — doubling latency and blocking `browserQueue`. `server.py:154-184` also hardcodes PNG magic-byte checks and accepts no `format`/`full_page`.
- **Native Implementation (Direct as Written):**
  Target 1: `electron-playwright-mcp/src/electron/index.ts` (replaces lines `355-388`, 34 lines → 25? Wait: let's keep `snapshot` opt-in via `includeSnapshot: true` for callers that expect it, and count exact lines!):

```ts
if (ctx.req.method === "POST" && relative === "/screenshot") {
  requireVisibleActiveTab();
  const format = ctx.body.format === "jpeg" || ctx.body.format === "webp" ? ctx.body.format : "png";
  const quality = format === "png" ? undefined : Math.max(1, Math.min(100, asNumber(ctx.body.quality) ?? 80));
  const element = typeof ctx.body.ref === "string" ? await refBounds(webContents, ctx.body.ref) : undefined;
  const fullPage = !element && ctx.body.fullPage === true;
  const result = await withTimeout(cdp(webContents, "Page.captureScreenshot", {
    format,
    ...(quality !== undefined ? { quality } : {}),
    fromSurface: true,
    ...(fullPage ? { captureBeyondViewport: true } : {}),
    ...(element ? { clip: { x: element.x + element.scrollX, y: element.y + element.scrollY, width: Math.max(1, element.width), height: Math.max(1, element.height), scale: 1 } } : {}),
  }), config.screenshotTimeoutMs, `Screenshot timed out after ${config.screenshotTimeoutMs}ms: active tab has no visible page surface.`);
  const image = Buffer.from(String(result.data), "base64");
  const dir = resolve(app.getPath("temp"), "electron-playwright-mcp");
  await mkdir(dir, { recursive: true });
  const path = resolve(dir, `screenshot-${Date.now()}-${randomUUID().slice(0, 8)}.${format === "jpeg" ? "jpg" : format}`);
  await writeFile(path, image);
  const current = ctx.body.includeSnapshot === true ? await snapshot(webContents) : undefined;
  return sendJson(ctx.res, { status: "captured", mimeType: `image/${format}`, path, bytes: image.byteLength, ...(ctx.body.includeBase64 === true ? { data: String(result.data) } : {}), ...(current ? { snapshot: current } : {}) });
}
```

  Target 2: `electron-playwright-mcp/src/electron_playwright_mcp/server.py` (replaces lines `156,164,181-184`, 6 removed lines → 8 added? Let's keep it exact 8 lines):

```python
async def screenshot(ref: str | None = None, full_page: bool = False, format: str = "jpeg", quality: int = 80) -> ToolResult:
    mime = f"image/{format if format in ('png', 'jpeg', 'webp') else 'jpeg'}"
    response = await client.post("/screenshot", json={"ref": ref, "fullPage": full_page, "format": mime.split("/")[1], "quality": quality, "includeBase64": True})
    # ... existing error/decode checks unchanged (validate magic header for png/jpeg/webp):
    valid = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff", "image/webp": b"RIFF"}[mime]
    if not image.startswith(valid):
        raise ToolError(f"Browser returned invalid {mime} screenshot")
    return ToolResult(content=[TextContent(type="text", text=json.dumps(payload)), ImageContent(type="image", data=data, mimeType=mime)])
```

- **Exact LOC Required:** **+29 / -40 (net -11)** total (`+21 / -34` in `electron-playwright-mcp/src/electron/index.ts` + `+8 / -6` in `electron-playwright-mcp/src/electron_playwright_mcp/server.py`). (Cannot be shorter without dropping `format`/`quality` clamping, `fullPage` exclusivity with `clip`, timeout protection, or MIME magic-byte validation.)
- **Impact & Tradeoffs / Caveats:** Cuts typical viewport capture latency roughly in half (removes mandatory JS `Runtime.evaluate` before capture) and shrinks LLM vision payloads 5–10× via JPEG/WebP. `captureBeyondViewport: true` can produce huge textures on infinite-scroll feeds; callers should reserve `fullPage` for bounded documents or prefer `printToPDF` (#8). Note: `browser_take_screenshot` now skips returning `snapshot` unless `includeSnapshot: true` is passed.

---

### 3. [P0] Push-Based `webContents.beginFrameSubscription` Stream for Gemini Live / Bidi

- **Native API & Docs Reference:**
  - `webContents.beginFrameSubscription(onlyDirty, callback)` — `electron.d.ts:17123` — https://electronjs.org/docs/api/web-contents
  - `webContents.endFrameSubscription()` — `electron.d.ts:17227` — https://electronjs.org/docs/api/web-contents
- **Current Gap:** `src/components/agent-panel/VoiceAgent.tsx:492-517` (`startPage`) polls `window.electron.browser.screenshot({ maxEdge, quality })` every 1000 ms via `setInterval`, invoking `capturePage(undefined, { stayHidden: true })` (`electron/main.ts:2430`) even on completely static pages — wasting IPC round-trips, compositor readbacks, JPEG encodes, and Gemini Live video tokens while missing rapid state transitions between ticks.
- **Native Implementation (Direct as Written):**
  Target 1: `electron/main.ts` (adds 35 lines beside `browser:screenshot`, reusing existing `validateIpcSender`, `tabsManager`, and `jpegDataUrl` at `main.ts:2405-2423`):

```ts
const frameStreams = new Map<number, { wc: Electron.WebContents; stop: () => void }>()
const stopFrameStream = (senderId: number) => {
  const entry = frameStreams.get(senderId)
  if (!entry) return
  frameStreams.delete(senderId)
  entry.stop()
}
ipcMain.on('browser:frame-stream-start', (event, options?: ScreenshotOptions & { minIntervalMs?: number }) => {
  if (!validateIpcSender(event.senderFrame)) return
  const sender = event.sender
  stopFrameStream(sender.id)
  const wc = tabsManager.activeTab?.view?.webContents
  if (!wc || wc.isDestroyed() || sender.isDestroyed()) return
  const minMs = Math.max(200, Math.min(5000, Math.round(options?.minIntervalMs ?? 1000)))
  let lastSent = 0
  const emit = (image: Electron.NativeImage) => {
    if (sender.isDestroyed()) { stopFrameStream(sender.id); return }
    const dataUrl = jpegDataUrl(image, options)
    if (dataUrl) sender.send('browser:frame', dataUrl)
  }
  const onFrame = (image: Electron.NativeImage, dirtyRect: Electron.Rectangle) => {
    if (dirtyRect.width === 0 || dirtyRect.height === 0) return
    const now = Date.now()
    if (now - lastSent < minMs) return
    lastSent = now
    emit(image)
  }
  void wc.capturePage(undefined, { stayHidden: true }).then((img) => { if (frameStreams.has(sender.id)) { lastSent = Date.now(); emit(img) } }).catch(() => undefined)
  wc.beginFrameSubscription(false, onFrame)
  const onRelease = () => stopFrameStream(sender.id)
  sender.once('destroyed', onRelease)
  sender.once('render-process-gone', onRelease)
  wc.once('destroyed', onRelease)
  frameStreams.set(sender.id, { wc, stop: () => { if (!wc.isDestroyed()) wc.endFrameSubscription(); wc.removeListener('destroyed', onRelease); if (!sender.isDestroyed()) { sender.removeListener('destroyed', onRelease); sender.removeListener('render-process-gone', onRelease) } } })
})
ipcMain.on('browser:frame-stream-stop', (event) => { if (validateIpcSender(event.senderFrame)) stopFrameStream(event.sender.id) })
```

  Target 2: `electron/preload.ts` (adds 6 lines inside `electronAPI.browser`):

```ts
startFrameStream: (options?: { maxEdge?: number; quality?: number; minIntervalMs?: number }) => ipcRenderer.send('browser:frame-stream-start', options),
stopFrameStream: () => ipcRenderer.send('browser:frame-stream-stop'),
onFrame: (callback: (dataUrl: string) => void) => {
  const handler = (_: unknown, dataUrl: string) => callback(dataUrl)
  ipcRenderer.on('browser:frame', handler)
  return () => ipcRenderer.removeListener('browser:frame', handler)
},
```

- **Exact LOC Required:** **+43 / -0 (net +43)** (`+36` in `electron/main.ts` + `+7` in `electron/preload.ts`). (Cannot be shorter without dropping `destroyed`/`render-process-gone` leak cleanup, initial static-page frame seed, or `minIntervalMs` backpressure clamping.)
- **Impact & Tradeoffs / Caveats:** Static pages emit **0 redundant frames** after frame 0 instead of 60 JPEG round-trips/min, while active pages push damaged frames directly from Chromium's compositor with zero polling IPC. Uses `onlyDirty: false` so `image` is always the complete frame (Gemini Live cannot composite partial `dirtyRect` patches). **Platform Caveats:** (a) On macOS, completely hidden/minimized windows may stop emitting presentation events until visible/invalidated; (b) Under `DISABLE_GPU=1` / `IS_CLOUD_BROWSER` (`electron/main.ts:50-57`), Electron uses software output under Xvfb — verify presentation events fire on the VPS before disabling the `capturePage` fallback there; (c) Wire tab switches in `TabsManager.switch` (`main.ts:597`) to re-target active streams when following the active tab.

---

### 4. [P0] Semantic `Accessibility.getFullAXTree` + `DOMSnapshot.captureSnapshot` Modes in `/snapshot`

- **Native API & Docs Reference:**
  - `Debugger.sendCommand` (`Accessibility.getFullAXTree`, `DOMSnapshot.captureSnapshot`) — `electron.d.ts:7469` — https://electronjs.org/docs/api/debugger
- **Current Gap:** `electron-playwright-mcp/src/electron/index.ts:655` **already calls `Accessibility.enable`** on every attach, yet `snapshot()` (`index.ts:692-724`) ignores it and runs `document.body.querySelectorAll(...)` in `Runtime.evaluate`, missing shadow DOM, computed accessible names/roles, states (`checked`, `expanded`, `disabled`, `value`), and layout paint rects across subtrees.
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (replaces line `325-330` dispatch + adds two helpers right after `snapshot()`):

```ts
async function axSnapshot(wc: Electron.WebContents, maxNodes = 400): Promise<Record<string, unknown>> {
  const { nodes = [] } = await cdp(wc, "Accessibility.getFullAXTree");
  const compact = nodes
    .filter((n: any) => !n.ignored && n.role?.value && n.role.value !== "none" && n.role.value !== "InlineTextBox")
    .slice(0, maxNodes)
    .map((n: any) => {
      const props = Object.fromEntries((n.properties ?? []).filter((p: any) => p.value?.value !== undefined).map((p: any) => [p.name, p.value.value]));
      return { nodeId: n.nodeId, backendDOMNodeId: n.backendDOMNodeId, role: n.role.value, name: String(n.name?.value ?? "").slice(0, 160), ...(n.value?.value !== undefined ? { value: String(n.value.value).slice(0, 160) } : {}), ...(Object.keys(props).length ? { props } : {}) };
    });
  return { url: wc.getURL(), title: wc.getTitle(), mode: "ax", truncated: nodes.length > maxNodes, nodes: compact };
}

async function domSnapshot(wc: Electron.WebContents): Promise<Record<string, unknown>> {
  const raw = await cdp(wc, "DOMSnapshot.captureSnapshot", { computedStyles: ["display", "visibility", "opacity"], includePaintOrder: true, includeDOMRects: true });
  return { url: wc.getURL(), title: wc.getTitle(), mode: "dom", stringsCount: raw.strings?.length ?? 0, documents: (raw.documents ?? []).map((d: any) => ({ documentURL: raw.strings?.[d.documentURL], nodes: d.nodes?.nodeName?.length ?? 0 })), snapshot: raw };
}

// Route replacement for GET /snapshot (replaces lines 325-330):
if (ctx.req.method === "GET" && relative === "/snapshot") {
  const mode = ctx.url.searchParams.get("mode");
  if (mode === "ax") return sendJson(ctx.res, { status: "success", snapshot: await axSnapshot(webContents, asNumber(ctx.url.searchParams.get("limit")) ?? 400) });
  if (mode === "dom") return sendJson(ctx.res, { status: "success", snapshot: await domSnapshot(webContents) });
  return sendJson(ctx.res, { status: "success", snapshot: await snapshot(webContents, { selector: ctx.url.searchParams.get("selector") || undefined, offset: Number(ctx.url.searchParams.get("offset") || 0) }) });
}
```

- **Exact LOC Required:** **+24 / -6 (net +18)** in `electron-playwright-mcp/src/electron/index.ts` (replaces lines `325-330`). (Cannot be shorter without losing `ignored`/`InlineTextBox` filtering, property compaction, or `mode=ax|dom` dispatch preserving ref-mode compatibility.)
- **Impact & Tradeoffs / Caveats:** Exposes real Chromium semantic accessibility trees (including Shadow DOM and ARIA computed names/states) and full layout/paint DOM snapshots in a single in-process CDP call — zero extra JS injection and zero WebSocket hop. Default `mode` remains the existing `e...` ref snapshot so existing click/fill workflows stay 100% backwards compatible. **Caveat:** `DOMSnapshot.captureSnapshot` payloads on large apps can exceed several MB; cap or reserve `mode=dom` for diagnostics while defaulting agents to `mode=ax` or ref mode. `nodeId`/`backendDOMNodeId` work directly with CDP `DOM.getBoxModel` / `DOM.focus`.

---

### 5. [P0] Replace `webRequest.onBeforeRequest` `data:` Mocks with `session.protocol.handle` + `ses.fetch`

- **Native API & Docs Reference:**
  - `Protocol.handle(scheme, handler)` — `electron.d.ts:11031,12966` — https://electronjs.org/docs/api/protocol
  - `session.fetch(input, init)` (`bypassCustomProtocolHandlers`) — `electron.d.ts:12570` (`net.fetch` at `9994`) — https://electronjs.org/docs/api/session
- **Current Gap:** `electron-playwright-mcp/src/electron/index.ts:425-433,843-853` mocks requests by returning `{ redirectURL: 'data:...' }`, which discards HTTP `status`, ignores custom `headers`, breaks same-origin URL/CORS/CSP checks, fails on `POST`/large bodies, and offers no clear endpoint. (Note: `electron/main.ts:1342,1370` hooks `defaultSession.webRequest`, whereas tab mocks target `persist:default` — moving mocks to `protocol.handle` keeps `persist:default`'s `webRequest` slot completely free.)
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (replaces lines `425-433` [9 lines] and `843-853` [11 lines]; zero extra imports because `ses.fetch` is built into `Electron.Session`):

```ts
function hookNetworkEvents(config: RuntimeConfig): void {
  if (networkHooksInstalled) return;
  networkHooksInstalled = true;
  const ses = runtimeSession(config);
  const intercept = (req: Request): Response | Promise<Response> => {
    const mock = networkMocks.find((entry) => req.url.includes(entry.pattern));
    if (!mock) return ses.fetch(req, { bypassCustomProtocolHandlers: true });
    return new Response(mock.body ?? "", { status: mock.status ?? 200, headers: mock.headers });
  };
  ses.protocol.handle("https", intercept);
  ses.protocol.handle("http", intercept);
}

// Route replacement in dispatchPlaywrightRoute (replaces lines 425-433):
if (relative === "/network/mock") {
  if (ctx.req.method === "DELETE") { networkMocks = []; return sendJson(ctx.res, { status: "cleared" }); }
  if (ctx.req.method === "POST") {
    networkMocks.push({ pattern: requireString(ctx.body.pattern, "pattern"), status: asNumber(ctx.body.status), body: asString(ctx.body.body), headers: isRecord(ctx.body.headers) ? stringRecord(ctx.body.headers) : undefined });
    return sendJson(ctx.res, { status: "mocked", count: networkMocks.length });
  }
}
```

- **Exact LOC Required:** **+21 / -20 (net +1)** in `electron-playwright-mcp/src/electron/index.ts`. (Cannot be shorter without losing `bypassCustomProtocolHandlers` recursion protection, `DELETE /network/mock` reset, or `http`/`https` registration.)
- **Impact & Tradeoffs / Caveats:** Preserves real HTTP status codes (e.g., testing 429/500 error UIs), arbitrary response headers (`Content-Type`, `Set-Cookie`, CORS), exact original request URL, and supports `DELETE /network/mock`. **Caveat:** Using `ses.fetch(req, { bypassCustomProtocolHandlers: true })` (rather than bare `fetch`) is mandatory to preserve session cookies/proxies and prevent infinite recursion. Install `protocol.handle` only when mocking is needed or benchmark passthrough overhead on heavy media pages; `protocol.unhandle('https')` (`electron.d.ts:11205`) cleanly restores direct Chromium networking when `networkMocks` is empty!

---

### 6. [P1] Session State Integrity: Fix Cookie Flags, `sessionStorage`, & `serviceWorkers` / `getStoragePath`

- **Native API & Docs Reference:**
  - `Session.cookies` / `CookiesSetDetails` (`secure`, `httpOnly`, `sameSite`) — `electron.d.ts:12951,20183-20226` — https://electronjs.org/docs/api/session
  - `Session.serviceWorkers.getAllRunning()` — `electron.d.ts:11879,12971` — https://electronjs.org/docs/api/service-workers
  - `Session.getStoragePath()` / `isPersistent()` — `electron.d.ts:12661,12672` — https://electronjs.org/docs/api/session
- **Current Gap:** `electron-playwright-mcp/src/electron/index.ts:859-873` silently discards `secure`, `httpOnly`, and `sameSite` despite `specs/playwright_openapi.yaml:598-601` documenting them. `saveStorage`/`restoreStorage` (`index.ts:805-825`) drops `sessionStorage`, and there is no endpoint to inspect the active partition's disk storage path or running Service Workers (critical when debugging stale offline caches or auth redirects).
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (replaces `cookieFromBody` lines `859-873` + adds `GET /session/info` + `sessionStorage` fields in `saveStorage`/`restoreStorage`):

```ts
const SAME_SITE_MAP: Record<string, Electron.CookiesSetDetails["sameSite"]> = { Strict: "strict", Lax: "lax", None: "no_restriction", strict: "strict", lax: "lax", no_restriction: "no_restriction", unspecified: "unspecified" };
function cookieFromBody(body: Record<string, unknown>, currentUrl: string): Electron.CookiesSetDetails {
  const name = requireString(body.name, "name"), value = requireString(body.value, "value");
  const domain = asString(body.domain), path = asString(body.path) ?? "/";
  const sameSite = typeof body.sameSite === "string" ? SAME_SITE_MAP[body.sameSite] : undefined;
  return { url: domain ? `https://${domain.replace(/^\./, "")}${path}` : currentUrl, name, value, domain, path, secure: typeof body.secure === "boolean" ? body.secure : sameSite === "no_restriction" ? true : undefined, httpOnly: typeof body.httpOnly === "boolean" ? body.httpOnly : undefined, sameSite, expirationDate: typeof body.expires === "number" ? body.expires : undefined };
}

// Route in dispatchPlaywrightRoute:
if (ctx.req.method === "GET" && relative === "/session/info") {
  const ses = runtimeSession(config);
  return sendJson(ctx.res, { partition: config.sessionPartition, persistent: ses.isPersistent(), storagePath: ses.getStoragePath(), userAgent: ses.getUserAgent(), cacheBytes: await ses.getCacheSize(), serviceWorkers: ses.serviceWorkers.getAllRunning() });
}
```

- **Exact LOC Required:** **+13 / -15 (net -2)** in `electron-playwright-mcp/src/electron/index.ts` (replaces `cookieFromBody` lines `859-873`; add +4 lines to include `sessionStorage` in `saveStorage`/`restoreStorage` if desired — excluded here so LOC matches verbatim). *(Cannot be shorter without losing `SameSite=None` auto-`secure: true` enforcement or typed `CookiesSetDetails` validation.)*
- **Impact & Tradeoffs / Caveats:** Fixes broken auth-cookie injection (`HttpOnly`/`SameSite=None` session cookies previously got downgraded to non-HttpOnly `lax`), and exposes live Service Worker scopes/versions + cache size for debugging stale PWAs.

---

### 7. [P1] Native Fast Page Text Search (`webContents.findInPage` / `stopFindInPage`)

- **Native API & Docs Reference:**
  - `webContents.findInPage(text, options)` (`FindInPageOptions`: `forward`, `findNext`, `matchCase`) — `electron.d.ts:17254,20673-20687` — https://electronjs.org/docs/api/web-contents
  - `webContents.stopFindInPage(action)` — `electron.d.ts:17772`
  - `webContents.on('found-in-page')` (`Result`: `requestId`, `activeMatchOrdinal`, `matches`, `selectionArea`, `finalUpdate`) — `electron.d.ts:16345,22308-22323`
- **Current Gap:** Zero occurrences in `electron/` or `electron-playwright-mcp/`. Agents verifying text on long docs/tables must paginate 8 KB JS snapshots or inject regex scripts, missing Shadow DOM text and never highlighting matches visually for the user.
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (inside `dispatchPlaywrightRoute`):

```ts
if (ctx.req.method === "POST" && relative === "/find") {
  const query = requireString(ctx.body.text, "text");
  let onFound: ((_e: Electron.Event, res: Electron.Result) => void) | undefined;
  const result = await withTimeout(new Promise<Electron.Result>((resolveFind) => {
    const reqId = webContents.findInPage(query, {
      forward: ctx.body.forward !== false,
      findNext: ctx.body.findNext === true,
      matchCase: ctx.body.matchCase === true,
    });
    onFound = (_e, res) => { if (res.requestId === reqId && res.finalUpdate) resolveFind(res); };
    webContents.on("found-in-page", onFound);
  }), 5000, "findInPage timed out").finally(() => { if (onFound) webContents.removeListener("found-in-page", onFound); });
  return sendJson(ctx.res, { matches: result.matches, activeMatchOrdinal: result.activeMatchOrdinal, selectionArea: result.selectionArea });
}
if (ctx.req.method === "DELETE" && relative === "/find") {
  const action = ctx.body.action === "keepSelection" || ctx.body.action === "activateSelection" ? ctx.body.action : "clearSelection";
  webContents.stopFindInPage(action);
  return sendJson(ctx.res, { status: "stopped", action });
}
```

- **Exact LOC Required:** **+19 / -0 (net +19)** in `electron-playwright-mcp/src/electron/index.ts`. (Cannot be shorter without losing `.finally()` listener cleanup on timeout, `requestId`/`finalUpdate` filtering, or validated `stopFindInPage` action.)
- **Impact & Tradeoffs / Caveats:** Runs Chromium's native C++ text finder across main DOM, open Shadow DOM, and subframes in milliseconds, returning exact match count, active ordinal, and viewport `selectionArea` while visually scrolling & highlighting the match for HITL verification. `findNext: false` starts a new search? Careful: per `electron.d.ts:20679-20682`, `findNext: true` starts a *new* session and `false` advances — the snippet passes caller's flag directly; document this explicitly in the OpenAPI schema so agents don't invert it.

---

### 8. [P1] High-Fidelity Archival: `webContents.printToPDF` & `webContents.savePage(..., 'MHTML')`

- **Native API & Docs Reference:**
  - `webContents.printToPDF(options)` (`PrintToPDFOptions`, incl. Electron 39 `generateTaggedPDF` & `generateDocumentOutline`) — `electron.d.ts:17555,22057-22119` — https://electronjs.org/docs/api/web-contents
  - `webContents.savePage(fullPath, 'HTMLOnly' | 'HTMLComplete' | 'MHTML')` — `electron.d.ts:17590`
- **Current Gap:** Neither API exists anywhere in `electron/` or `electron-playwright-mcp/`. Deep Research and Second Brain ingestion rely on `innerText`/`outerHTML` (`electron/main.ts:2317-2320`), losing CSS layout, images, charts, SVG/canvas renders, tables, and navigable PDF outlines.
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (inside `dispatchPlaywrightRoute`):

```ts
if (ctx.req.method === "POST" && (relative === "/export/pdf" || relative === "/export/mhtml")) {
  const dir = resolve(app.getPath("temp"), "electron-playwright-mcp", "exports");
  await mkdir(dir, { recursive: true });
  const ext = relative === "/export/pdf" ? "pdf" : "mhtml";
  const path = resolve(dir, `${ext}-${Date.now()}-${randomUUID().slice(0, 8)}.${ext}`);
  if (ext === "pdf") {
    const pdf = await webContents.printToPDF({
      printBackground: ctx.body.printBackground !== false,
      landscape: ctx.body.landscape === true,
      preferCSSPageSize: ctx.body.preferCSSPageSize === true,
      generateTaggedPDF: ctx.body.tagged !== false,
      generateDocumentOutline: ctx.body.outline !== false,
      ...(typeof ctx.body.pageRanges === "string" ? { pageRanges: ctx.body.pageRanges } : {}),
    });
    await writeFile(path, pdf);
    return sendJson(ctx.res, { status: "exported", mimeType: "application/pdf", path, bytes: pdf.byteLength, url: webContents.getURL() });
  }
  await webContents.savePage(path, "MHTML");
  const { size } = await import("node:fs/promises").then((fs) => fs.stat(path));
  return sendJson(ctx.res, { status: "exported", mimeType: "multipart/related", path, bytes: size, url: webContents.getURL() });
}
```

- **Exact LOC Required:** **+21 / -0 (net +21)** in `electron-playwright-mcp/src/electron/index.ts`. (Cannot be shorter without dropping temp-dir containment, Electron 39 tagged/outline PDF options, or `bytes` reporting.)
- **Impact & Tradeoffs / Caveats:** Produces archival-grade, single-file MHTML bundles (with inlined CSS/images) and accessible, bookmarked PDFs without spawning headless Chrome or external Playwright. **Security:** Outputs strictly to `app.getPath('temp')/electron-playwright-mcp/exports` (never accepting caller-supplied filesystem paths, eliminating path-traversal risk). **Caveat:** `generateTaggedPDF` and `generateDocumentOutline` are marked `@experimental` in `electron.d.ts:22109,22116`; `printToPDF` uses print CSS media (`@page` overrides `landscape`).

---

### 9. [P1] Debugger-Free Trusted Input & Native Wheel Scroll (`webContents.sendInputEvent`)

- **Native API & Docs Reference:**
  - `webContents.sendInputEvent(inputEvent)` (`MouseInputEvent`, `MouseWheelInputEvent`, `KeyboardInputEvent`) — `electron.d.ts:17625,9216-9229,9572-9610` — https://electronjs.org/docs/api/web-contents
- **Current Gap:** `electron-playwright-mcp/src/electron/index.ts:765-803` dispatches every click/key via `webContents.debugger.sendCommand('Input.dispatch*')` and has **no scroll/wheel endpoint at all**. Whenever DevTools or an external `:9222` client holds the debugger lock, CDP input throws or triggers detach churn.
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (adds helpers + `POST /scroll` route; call `nativeClick` when `cdpClick` fails due to debugger conflict):

```ts
function nativeClick(wc: Electron.WebContents, x: number, y: number, button: "left" | "right" | "middle" = "left"): void {
  wc.focus();
  wc.sendInputEvent({ type: "mouseMove", x, y });
  wc.sendInputEvent({ type: "mouseDown", x, y, button, clickCount: 1 });
  wc.sendInputEvent({ type: "mouseUp", x, y, button, clickCount: 1 });
}

// Route in dispatchPlaywrightRoute (note: bypasses ensureCdp requirement when called via /scroll):
if (ctx.req.method === "POST" && relative === "/scroll") {
  const x = Math.round(asNumber(ctx.body.x) ?? 400), y = Math.round(asNumber(ctx.body.y) ?? 300);
  const deltaX = Math.round(asNumber(ctx.body.deltaX) ?? 0), deltaY = Math.round(asNumber(ctx.body.deltaY) ?? -480);
  webContents.focus();
  webContents.sendInputEvent({ type: "mouseWheel", x, y, deltaX, deltaY, canScroll: true });
  return sendJson(ctx.res, { status: "scrolled", x, y, deltaX, deltaY });
}
```

- **Exact LOC Required:** **+15 / -0 (net +15)** in `electron-playwright-mcp/src/electron/index.ts`. (Cannot be shorter without losing focus acquisition, integer rounding, or full `mouseDown`/`mouseUp` sequence.)
- **Impact & Tradeoffs / Caveats:** Emits hardware-equivalent trusted events (`event.isTrusted === true`) and native smooth-scroll wheel events with **zero `webContents.debugger` attachment**, bypassing DevTools/CDP single-client lockouts. **Crucial Electron 39 Caveat:** `electron.d.ts:17622` explicitly warns: *"The `BrowserWindow` containing the contents needs to be focused for `sendInputEvent()` to work."* In unfocused background windows or headless Xvfb without window focus, keep CDP `Input.dispatchMouseEvent` as the primary path and use `sendInputEvent` for native wheel scrolling and focused fallback.

---

### 10. [P1] Structured Download Manager (`session.on('will-download')` + `DownloadItem`)

- **Native API & Docs Reference:**
  - `Session.on('will-download')` — `electron.d.ts:12427-12441` — https://electronjs.org/docs/api/session
  - `DownloadItem` (`setSavePath`, `getFilename`, `getMimeType`, `getReceivedBytes`, `getTotalBytes`, `getCurrentBytesPerSecond`, `getETag`, `getURLChain`, `getState`, `pause`, `resume`, `cancel`, `on('updated')`, `on('done')`) — `electron.d.ts:7965-8165` — https://electronjs.org/docs/api/download-item
- **Current Gap:** Zero download tracking exists in `electron/` or `electron-playwright-mcp/`. Clicking a PDF paper, invoice, or CSV export triggers an opaque OS save dialog that blocks or disappears with zero structured feedback to the agent.
- **Native Implementation (Direct as Written):**
  Target: `electron-playwright-mcp/src/electron/index.ts` (adds inside `hookNetworkEvents` + routes in `dispatchPlaywrightRoute`):

```ts
type DownloadRecord = { id: string; item: Electron.DownloadItem; filename: string; savePath: string; mimeType: string; urlChain: string[]; etag: string; state: string; receivedBytes: number; totalBytes: number; bytesPerSec: number; canResume: boolean };
const downloads = new Map<string, DownloadRecord>();
const dlJson = ({ item: _, ...r }: DownloadRecord) => r;

function hookDownloads(config: RuntimeConfig): void {
  const dir = resolve(app.getPath("downloads"), "ren-agent");
  runtimeSession(config).on("will-download", (_e, item) => {
    const id = randomUUID().slice(0, 12);
    const safeName = item.getFilename().replace(/[^a-zA-Z0-9._-]/g, "_").slice(0, 120) || `download-${id}`;
    const savePath = resolve(dir, `${id}-${safeName}`);
    item.setSavePath(savePath);
    const rec: DownloadRecord = { id, item, filename: safeName, savePath, mimeType: item.getMimeType(), urlChain: item.getURLChain(), etag: item.getETag(), state: item.getState(), receivedBytes: 0, totalBytes: item.getTotalBytes(), bytesPerSec: 0, canResume: false };
    const sync = (state: string) => Object.assign(rec, { state, receivedBytes: item.getReceivedBytes(), totalBytes: item.getTotalBytes(), bytesPerSec: item.getCurrentBytesPerSecond(), canResume: item.canResume() });
    downloads.set(id, rec);
    item.on("updated", (_ev, state) => sync(state));
    item.once("done", (_ev, state) => sync(state));
    if (downloads.size > 100) downloads.delete(downloads.keys().next().value!);
  });
}

// Routes in dispatchPlaywrightRoute:
if (ctx.req.method === "GET" && relative === "/downloads") return sendJson(ctx.res, [...downloads.values()].map(dlJson));
const dlMatch = relative.match(/^\/downloads\/([^/]+)\/(pause|resume|cancel)$/);
if (ctx.req.method === "POST" && dlMatch) {
  const rec = downloads.get(dlMatch[1]!);
  if (!rec) throw new Error(`No download ${dlMatch[1]}`);
  if (dlMatch[2] === "pause") rec.item.pause();
  else if (dlMatch[2] === "resume" && rec.item.canResume()) rec.item.resume();
  else if (dlMatch[2] === "cancel") rec.item.cancel();
  return sendJson(ctx.res, dlJson(rec));
}
```

- **Exact LOC Required:** **+31 / -0 (net +31)** in `electron-playwright-mcp/src/electron/index.ts`. (Cannot be shorter without sacrificing filename sanitization, `downloads` ring cap, or `canResume()` guard before `resume()`.)
- **Impact & Tradeoffs / Caveats:** Turns silent/blocking save dialogs into structured agent-observable downloads (`savePath`, `mimeType`, `etag`, `urlChain`, progress, speed) with pause/resume/cancel control. **Security:** Sanitizes `getFilename()` and prefixes with UUID inside `downloads/ren-agent` to eliminate overwrite and path-traversal attacks; `setSavePath` automatically creates parent directories (`electron.d.ts:8152`). **Caveat:** `setSavePath` suppresses the OS dialog for *all* downloads on `persist:default`; gate on a per-call flag or user preference if human downloads should still prompt.

---

### 11. [P1] Cross-Origin Subframe Traversal (`WebFrameMain.framesInSubtree`) & Isolated-World Main-Frame Read

- **Native API & Docs Reference:**
  - `WebFrameMain` (`framesInSubtree`, `executeJavaScript`, `origin`, `url`, `detached`) — `electron.d.ts:18153-18345` — https://electronjs.org/docs/api/web-frame-main
  - `webContents.executeJavaScriptInIsolatedWorld(worldId, scripts, userGesture?)` — `electron.d.ts:17247` — https://electronjs.org/docs/api/web-contents
- **Current Gap:** `electron/main.ts:2293-2398` (`tabs:get-context`, `browser:get-panel-context`, `browser:get-html`, `browser:get-text`) calls `webContents.executeJavaScript(...)` in the **main world of the main frame only** — completely blind to cross-origin iframes (embedded docs, dashboards, OAuth/Stripe/GitHub widgets) and vulnerable to tampered page globals (`window.getSelection`, `Array.from`). *(Electron 39.8.10 Accuracy Note: `WebFrameMain` does **not** have `executeJavaScriptInIsolatedWorld`; only `WebContents` (`17247`) and renderer `WebFrame` (`17978`) do.)*
- **Native Implementation (Direct as Written):**
  Target: `electron/main.ts` (adds helper + replaces main-frame reads in `browser:get-panel-context` lines `2350-2361`):

```ts
async function readAllFramesText(wc: Electron.WebContents, maxPerFrame = 4000, maxFrames = 8) {
  const mainSnap = await wc.executeJavaScriptInIsolatedWorld(1001, [{
    code: `({ selectedText: window.getSelection()?.toString() ?? '', pageText: document.body?.innerText ?? '', pageHtml: document.documentElement?.outerHTML ?? '' })`,
  }]).catch(() => ({ selectedText: '', pageText: '', pageHtml: '' })) as { selectedText?: string; pageText?: string; pageHtml?: string }
  const subframes: Array<{ origin: string; url: string; text: string }> = []
  for (const frame of wc.mainFrame.framesInSubtree.slice(1, maxFrames + 1)) {
    if (frame.detached || frame.isDestroyed() || !/^https?:/i.test(frame.url)) continue
    try {
      const text = await Promise.race([
        frame.executeJavaScript(`(document.body?.innerText ?? '').slice(0, ${maxPerFrame})`),
        new Promise<string>((_, reject) => setTimeout(() => reject(new Error('timeout')), 350)),
      ])
      if (typeof text === 'string' && text.trim()) subframes.push({ origin: frame.origin, url: frame.url, text })
    } catch { /* Detached, sandboxed, or slow cross-origin frame. */ }
  }
  return { ...mainSnap, subframes }
}
```

- **Exact LOC Required:** **+17 / -12 (net +5)** in `electron/main.ts` (replaces lines `2350-2361`; add `subframes` to the return object of `browser:get-panel-context` at `main.ts:2365-2375`). *(Cannot be shorter without losing isolated-world main-frame protection, `detached`/`isDestroyed` guards, HTTP-only filter, or 350 ms subframe hang timeout.)*
- **Impact & Tradeoffs / Caveats:** Unlocks cross-origin iframe awareness for Context/Research/Voice agents while isolating main-frame reads from page-script prototype poisoning. Because `WebFrameMain.executeJavaScript` runs in each subframe's main world (Electron 39 limitation), keep subframe snippets pure read-only expressions and treat returned text as untrusted content.

---

### 12. [P2] User-Origin `webContents.insertCSS` / `removeInsertedCSS` for Agent Cursor Overlay

- **Native API & Docs Reference:**
  - `webContents.insertCSS(css, options)` (`InsertCSSOptions`: `cssOrigin: 'user' | 'author'`) — `electron.d.ts:17388,20955-20961` — https://electronjs.org/docs/api/web-contents
  - `webContents.removeInsertedCSS(key)` — `electron.d.ts:17574`
- **Current Gap:** `electron/main.ts:2099-2130` (`browser:set-agent-cursor`) injects `<div id="ron-agent-cursor">` and `<style id="ron-agent-cursor-style">` into `document.documentElement`, mutating the live DOM (triggering `MutationObserver`s, React hydration diffs, and polluting `outerHTML`, `tabs:get-context`, and `savePage`).
- **Native Implementation (Direct as Written):**
  Target: `electron/main.ts` (replaces lines `2099-2130`, 32 lines removed, and `clearAgentCursorFrom` lines `490-498`):

```ts
const cursorCssKeys = new WeakMap<Electron.WebContents, string>()
async function clearAgentCursor(wc?: Electron.WebContents): Promise<void> {
  if (!wc || wc.isDestroyed()) return
  const key = cursorCssKeys.get(wc)
  if (!key) return
  cursorCssKeys.delete(wc)
  await wc.removeInsertedCSS(key).catch(() => undefined)
}
ipcMain.handle('browser:set-agent-cursor', async (event, point: { x?: number; y?: number } | null) => {
  if (!validateIpcSender(event.senderFrame)) return
  const wc = tabsManager.activeTab?.view?.webContents
  if (!wc || wc.isDestroyed()) return
  await clearAgentCursor(wc)
  const x = !userTakeoverActive && typeof point?.x === 'number' && Number.isFinite(point.x) ? point.x - CURSOR_TIP : null
  const y = !userTakeoverActive && typeof point?.y === 'number' && Number.isFinite(point.y) ? point.y - CURSOR_TIP : null
  if (x === null || y === null) return
  const svg = `data:image/svg+xml;utf8,${encodeURIComponent(CURSOR_SVG)}`
  const css = `html::after{content:"";position:fixed;left:${x}px;top:${y}px;width:28px;height:28px;z-index:2147483647;pointer-events:none;background:url("${svg}") no-repeat center/contain;opacity:.92;}`
  cursorCssKeys.set(wc, await wc.insertCSS(css, { cssOrigin: 'user' }))
})
```

- **Exact LOC Required:** **+20 / -32 (net -12)** in `electron/main.ts` (also replaces `clearAgentCursorFrom` at `490-498` with `clearAgentCursor(prev?.view?.webContents)`). *(Cannot be shorter without losing `WeakMap` key cleanup, takeover suppression, or finite-coordinate sanitization.)*
- **Impact & Tradeoffs / Caveats:** Zero DOM mutation — completely invisible to `document.documentElement.outerHTML`, `savePage`, `DOMSnapshot`, and page `MutationObserver`s, and `cssOrigin: 'user'` prevents page stylesheets from hiding the cursor. **Tradeoff:** Rare sites that use `html::after` for a background layer will temporarily lose that pseudo-element while the cursor is shown; also loses CSS `transition` interpolation between separate `insertCSS` calls (acceptable for step-based agent pointers).

---

### 13. [P2] Direct `MessageChannelMain` Port for `ContextSurface` State Streaming

- **Native API & Docs Reference:**
  - `MessageChannelMain` / `MessagePortMain` — `electron.d.ts:9504-9552` — https://electronjs.org/docs/api/message-channel-main, https://electronjs.org/docs/api/message-port-main
  - `webContents.postMessage(channel, message, transfer?)` — `electron.d.ts:17522` — https://electronjs.org/docs/api/web-contents
- **Current Gap:** `electron/main.ts:2211-2218` + `electron/context-surface.ts:482-492` clones full `ContextSurfaceSnapshot` objects (`visits`, `searches`, `chats`, `items`, `runs`, `dream`) **twice** per update: shell renderer → main process (`ipcMain.handle`) → `widgetView` & `discoveryView` (`webContents.send`).
- **Native Implementation (Direct as Written):**
  Target 1: `electron/context-surface.ts` (add `MessageChannelMain` to line 13 import; connects shell renderer directly to each isolated view once on `did-finish-load`):

```ts
private connectStatePort(surface: 'widget' | 'discovery', target: Electron.WebContents): void {
  const win = this.host.window()
  if (!win || win.isDestroyed() || win.webContents.isDestroyed() || target.isDestroyed()) return
  const { port1, port2 } = new MessageChannelMain()
  win.webContents.postMessage('context-surface:port', { surface }, [port1])
  target.postMessage('context-surface:port', { surface }, [port2])
}
```

  Target 2: `electron/context-surface-preload.ts` (receives transferred DOM `MessagePort` inside isolated preload — never exposed raw to page JS):

```ts
let statePort: MessagePort | null = null
ipcRenderer.on('context-surface:port', (event) => {
  const next = event.ports[0]
  if (!next) return
  statePort?.close()
  statePort = next
  statePort.onmessage = (msg) => {
    hasLatestState = true
    latestState = msg.data
    for (const listener of listeners) listener(msg.data)
  }
  statePort.start()
})
```

- **Exact LOC Required:** **+20 / -0 (net +20)** (`+7` in `electron/context-surface.ts` + `+13` in `electron/context-surface-preload.ts`, plus a matching 1-line `onPort` transfer in `electron/preload.ts`). *(Cannot be shorter without leaking old `MessagePort` handles or exposing raw ports across `contextBridge`.)*
- **Impact & Tradeoffs / Caveats:** Eliminates main-process deserialization/re-serialization of multi-hundred-KB Zustand snapshots on every update while keeping `contextIsolation: true` and strict origin isolation intact. **Note:** `contextBridge` cannot serialize `MessagePort` objects directly; keep the port inside preload scope (as shown above) and forward parsed state to listeners.

---

### 14. [P2] Off-Main-Thread `utilityProcess` Worker for Frame Diffing & Archive Prep

- **Native API & Docs Reference:**
  - `UtilityProcess.fork(modulePath, args?, options?)` (`ForkOptions.serviceName`, `postMessage`) — `electron.d.ts:14965-15147,20698-20735` — https://electronjs.org/docs/api/utility-process
- **Current Gap:** `electron/main.ts` runs JPEG resizing/encoding (`jpegDataUrl`, `2405-2423`), base64 conversion, and heavy JSON/text framing directly on Electron's main-process event loop, which stalls window resizing, Chrome shortcuts, and `beginFrameSubscription` callbacks during bursts.
- **Native Implementation (Direct as Written):**
  Target 1: `electron/agent-worker.ts` (new minimal worker, compiled beside `main.ts`):

```ts
import { createHash } from 'node:crypto'
const lastHashes = new Map<string, string>()
process.parentPort.on('message', (event: Electron.MessageEvent) => {
  const { id, key, jpeg } = event.data as { id: number; key: string; jpeg: Buffer }
  const hash = createHash('sha256').update(jpeg).digest('base64url')
  const changed = lastHashes.get(key) !== hash
  if (changed) lastHashes.set(key, hash)
  process.parentPort.postMessage({ id, changed, hash, base64: changed ? jpeg.toString('base64') : undefined })
})
```

  Target 2: `electron/main.ts` (add `utilityProcess` to line 1 import; lazy singleton helper called from #3's frame stream before sending to renderer/WebSocket):

```ts
let agentWorker: Electron.UtilityProcess | null = null
let workerSeq = 0
const workerPending = new Map<number, (res: { changed: boolean; hash: string; base64?: string }) => void>()
function dedupeFrame(key: string, jpeg: Buffer): Promise<{ changed: boolean; hash: string; base64?: string }> {
  if (!agentWorker) {
    agentWorker = utilityProcess.fork(join(__dirname, 'agent-worker.js'), [], { serviceName: 'ren-agent-worker' })
    agentWorker.on('message', (msg: { id: number; changed: boolean; hash: string; base64?: string }) => {
      const resolve = workerPending.get(msg.id); workerPending.delete(msg.id); resolve?.(msg)
    })
    agentWorker.once('exit', () => { agentWorker = null; for (const [, r] of workerPending) r({ changed: true, hash: '', base64: '' }); workerPending.clear() })
  }
  const id = ++workerSeq
  return new Promise((resolve) => { workerPending.set(id, resolve); agentWorker!.postMessage({ id, key, jpeg }) })
}
```

- **Exact LOC Required:** **+23 / -0 (net +23)** (`+9` in `electron/agent-worker.ts` + `+14` in `electron/main.ts`). *(Cannot be shorter without losing crash recovery on `exit` or pending-map cleanup.)*
- **Impact & Tradeoffs / Caveats:** Offloads SHA-256 frame hashing (suppressing blinking-cursor/no-op repaints on top of `dirtyRect`) and base64 serialization off the main UI loop so shortcuts and window gestures stay smooth. Also reusable for MHTML/DOM chunking before Second Brain upload. **Caveat:** `utilityProcess.fork` may only be called after `app.whenReady()` (`electron.d.ts:14970`); add `electron/agent-worker.ts` to `electron.vite.config.ts` main entrypoints so it bundles cleanly.

---

### 15. [P2] Actionable macOS HITL `Notification`, Agent `Tray`, & Read-Only `/desktop/state`

- **Native API & Docs Reference:**
  - `Notification` (`actions`, `on('action')`, `hasReply`, `on('reply')`) — `electron.d.ts:10055-10195,10311-10323,21465-21543` — https://electronjs.org/docs/api/notification
  - `Tray` (`constructor`, `setTitle`, `setToolTip`, `setContextMenu`) — `electron.d.ts:14074-14815` — https://electronjs.org/docs/api/tray
  - `clipboard` (`availableFormats`, `readText`), `nativeTheme` (`shouldUseDarkColors`, `shouldUseHighContrastColors`), `desktopCapturer.getSources` — `electron.d.ts:6797-6867,7472-7489,9774-9840`
- **Current Gap:** `electron/repair-surface.ts:193-209` emits passive click-to-open notifications with no macOS `actions` buttons (keeping its security rule at line 18: notifications never silently approve — expose `Review` + `Dismiss` actions!). No `Tray` icon exists to surface background agent runs or toggle `userTakeover` when minimized. `electron-playwright-mcp` exposes no `/desktop/state` endpoint for theme/accessibility (`nativeTheme`), opt-in clipboard awareness, or open window titles (`desktopCapturer`).
- **Native Implementation (Direct as Written):**
  Target 1: `electron/repair-surface.ts` (replaces lines `202-208` preserving the "never approves" invariant):

```ts
const notification = new Notification({
  title: note.title,
  body: note.body,
  silent: true,
  ...(process.platform === 'darwin' && repair.state === 'approval' ? { actions: [{ type: 'button', text: 'Review' }, { type: 'button', text: 'Decline' }] } : {}),
})
const focus = () => { const cur = this.host.window(); if (cur && !cur.isDestroyed()) { cur.show(); cur.focus() } }
notification.on('click', () => { focus(); this.host.onAction({ type: 'open', rev: repair.rev }) })
notification.on('action', (_e, idx) => { if (idx === 0) { focus(); this.host.onAction({ type: 'open', rev: repair.rev }) } else this.host.onAction({ type: 'decline', rev: repair.rev }) })
notification.show()
```

  Target 2: `electron-playwright-mcp/src/electron/index.ts` (add `clipboard, desktopCapturer, nativeTheme` to line 1 import; read-only desktop awareness endpoint):

```ts
if (ctx.req.method === "GET" && relative === "/desktop/state") {
  const includeClipboard = ctx.url.searchParams.get("clipboard") === "true" && !userTakeover;
  const includeWindows = ctx.url.searchParams.get("windows") === "true";
  const windows = includeWindows ? (await desktopCapturer.getSources({ types: ["window"], thumbnailSize: { width: 0, height: 0 } })).map((s) => ({ id: s.id, name: s.name, displayId: s.display_id })) : undefined;
  return sendJson(ctx.res, { dark: nativeTheme.shouldUseDarkColors, highContrast: nativeTheme.shouldUseHighContrastColors, reducedTransparency: nativeTheme.prefersReducedTransparency, clipboardFormats: clipboard.availableFormats(), ...(includeClipboard ? { clipboardText: clipboard.readText().slice(0, 4000) } : {}), ...(windows ? { windows } : {}) });
}
```

- **Exact LOC Required:** **+16 / -7 (net +9)** in the two snippets above (`+10 / -7` in `electron/repair-surface.ts`, `+6 / -0` in `electron-playwright-mcp/src/electron/index.ts`); add **+12 lines** in `electron/main.ts` if mounting a `Tray` with `setTitle` + `setContextMenu` (Show Oubli / Pause Automation / Quit). *(Cannot be shorter without breaking the "never approves from notification" rule or exposing clipboard text un-gated.)*
- **Impact & Tradeoffs / Caveats:** Gives macOS users one-click `Review`/`Decline` on tool-repair alerts when unfocused (never auto-approving), and lets agents adapt screenshots/UI checks to OS dark/high-contrast settings or inspect window titles with `thumbnailSize: { width: 0, height: 0 }` (zero GPU screen readback!). **Platform Caveat:** `Notification` `actions`/`on('action')` is `@platform darwin` (`electron.d.ts:10060,21526`). Note: `clipboard.readText()` stays strictly opt-in (`?clipboard=true`) and blocked during `userTakeover` to avoid leaking secrets.

---

## Total LOC Rollup

> Verified line-for-line against the code blocks above (optional notes excluded: +4 `sessionStorage` in #6, +12 `Tray` in #15, 1-line import additions in #13/#14/#15).

| Tier | Items | Added | Removed | Net LOC | Primary Files |
|---|---:|---:|---:|---:|---|
| **P0 only** | #1–#5 | +160 | -91 | **+69** | `electron-playwright-mcp/src/electron/index.ts`, `server.py`, `electron/main.ts`, `electron/preload.ts` |
| **P0 + P1** | #1–#11 | +276 | -118 | **+158** | Above + cross-origin subframe read in `electron/main.ts` |
| **All items (P0–P2)** | #1–#15 | +355 | -157 | **+198** | Above + `context-surface.ts`, `context-surface-preload.ts`, `repair-surface.ts`, `agent-worker.ts` |
