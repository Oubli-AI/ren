import { app, BrowserWindow, dialog, session, type BrowserWindowConstructorOptions, type Cookie, type MessageBoxOptions } from "electron";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { mkdir, stat, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { URL } from "node:url";
import { randomUUID } from "node:crypto";

export interface ElectronPlaywrightMcpOptions {
  envFile?: string;
  electronPort?: number;
  electronPath?: string;
  playwrightPort?: number;
  playwrightPath?: string;
  remoteDebuggingPort?: number;
  sessionPartition?: string;
  userDataPath?: string;
  requireApproval?: boolean;
  /** Upper bound for one Page.captureScreenshot; a surfaceless view never answers. Default 10000 ms. */
  screenshotTimeoutMs?: number;
}

export interface ElectronPlaywrightMcpRuntime {
  electronServer: Server;
  playwrightServer: Server;
  electronUrl: string;
  playwrightUrl: string;
  cdpUrl: string;
  close(): Promise<void>;
}

export type SplitPanePosition = "left" | "right" | "top-left" | "bottom-left" | "top-right" | "bottom-right";
export type SplitLayoutName = "50-50" | "2x1-left" | "2x1-right" | "2x2";

export interface SplitLayoutSummary {
  mode: string;
  panes: Record<string, string>;
  groupedSlot?: string | null;
}

/** Host-app tab. Matches Playwright MCP `browser_tabs` (index, url, title). */
export interface AutomationTab {
  id: string;
  index: number;
  url: string;
  title: string;
  active: boolean;
  /** Whose tab it is: the person's ("user") or one an agent opened ("agent"). Omit when the host does not say. */
  owner?: "user" | "agent";
  /** false when the host has not attached this tab's view to a window (no compositor surface). Omit when unknown. */
  visible?: boolean;
  /** true when this tab is currently displayed in a split-view pane. */
  inSplit?: boolean;
  /** Split pane slot ('left', 'right', 'topLeft', 'bottomLeft', 'topRight', 'bottomRight') when inSplit is true. */
  pane?: string | null;
}

/**
 * Host tab bar. list / new / close / select / navigate / split / unsplit must all go through
 * this so page actions stay in the visible window.
 */
export interface TabController {
  list(): AutomationTab[];
  create(url?: string): AutomationTab;
  select(options: { index?: number; id?: string }): AutomationTab;
  close(options: { index?: number; id?: string }): { tabs: AutomationTab[] };
  navigate(options: { url?: string; direction?: string }): AutomationTab;
  getSplit?(): SplitLayoutSummary;
  split?(options: {
    index?: number;
    id?: string;
    position?: SplitPanePosition;
    layout?: SplitLayoutName;
    tabIds?: string[];
  }): { split: SplitLayoutSummary; tabs: AutomationTab[] };
  unsplit?(options: { index?: number; id?: string; all?: boolean }): { split: SplitLayoutSummary; tabs: AutomationTab[] };
}

interface RuntimeConfig {
  electronPort: number;
  electronPath: string;
  playwrightPort: number;
  playwrightPath: string;
  remoteDebuggingPort: number;
  sessionPartition: string;
  userDataPath?: string;
  requireApproval: boolean;
  screenshotTimeoutMs: number;
}

interface RequestContext {
  req: IncomingMessage;
  res: ServerResponse;
  url: URL;
  path: string;
  body: Record<string, unknown>;
}

interface AutomationSnapshot {
  title: string;
  url: string;
  text: string;
  tab?: AutomationTab;
  textTruncated: boolean;
  nextOffset: number | null;
  elements: Array<{
    ref: string;
    role: string;
    name: string;
    x: number;
    y: number;
    width: number;
    height: number;
  }>;
}

const DEFAULTS = {
  electronPort: 3000,
  electronPath: "/electron",
  playwrightPort: 8931,
  playwrightPath: "/mcp",
  remoteDebuggingPort: 9222,
  sessionPartition: "persist:default",
};

type NetEntry = {
  id: string;
  url: string;
  method: string;
  resourceType?: string;
  status?: number;
  mimeType?: string;
  error?: string;
};

type LogEntry = {
  level: string;
  text: string;
  url?: string;
  line?: number;
  frame?: string;
};

type DownloadRecord = {
  id: string;
  item: Electron.DownloadItem;
  filename: string;
  savePath: string;
  mimeType: string;
  urlChain: string[];
  etag: string;
  state: string;
  receivedBytes: number;
  totalBytes: number;
  bytesPerSec: number;
  canResume: boolean;
};

let registeredRuntime: Promise<ElectronPlaywrightMcpRuntime> | undefined;
const netByWc = new WeakMap<Electron.WebContents, NetEntry[]>();
const logsByWc = new WeakMap<Electron.WebContents, LogEntry[]>();
const cdpListeners = new WeakMap<Electron.WebContents, { msg: (...args: any[]) => void; detach: () => void; log: (...args: any[]) => void }>();
let networkMocks: Array<{ pattern: string; status?: number; body?: string; headers?: Record<string, string> }> = [];
let networkHooksInstalled = false;
let downloadsHookInstalled = false;
let downloadAutoSaveArmed = false;
const downloads = new Map<string, DownloadRecord>();
const dlJson = ({ item: _item, ...rest }: DownloadRecord) => rest;
let userTakeover = false;

function pushCapped<T>(arr: T[], item: T, max = 500): void {
  if (arr.length >= max) arr.shift();
  arr.push(item);
}

export function setUserTakeover(active: boolean): void {
  userTakeover = Boolean(active);
}

export function isUserTakeover(): boolean {
  return userTakeover;
}

export function configureElectronPlaywrightMcp(options: ElectronPlaywrightMcpOptions = {}): RuntimeConfig {
  loadEnv(options.envFile);
  const config = readConfig(options);

  if (config.userDataPath) {
    mkdirSync(config.userDataPath, { recursive: true });
    app.setPath("userData", config.userDataPath);
  }

  app.commandLine.appendSwitch("remote-debugging-address", "127.0.0.1");
  app.commandLine.appendSwitch("remote-debugging-port", String(config.remoteDebuggingPort));
  return config;
}

export function registerElectronPlaywrightMcp(options: ElectronPlaywrightMcpOptions = {}): Promise<ElectronPlaywrightMcpRuntime> {
  if (registeredRuntime) {
    return registeredRuntime;
  }

  const config = configureElectronPlaywrightMcp(options);
  registeredRuntime = app.whenReady().then(() => startElectronPlaywrightMcp(config));
  return registeredRuntime;
}

export async function startElectronPlaywrightMcp(config: RuntimeConfig | ElectronPlaywrightMcpOptions = {}): Promise<ElectronPlaywrightMcpRuntime> {
  const resolved = isRuntimeConfig(config) ? config : readConfig(config);
  hookDownloads(resolved);

  const electronServer = createServer((req, res) => {
    handle(req, res, resolved.electronPath, (ctx) => handleElectronRoute(ctx, resolved)).catch((error) =>
      sendError(res, error),
    );
  });

  const playwrightServer = createServer((req, res) => {
    handle(req, res, resolved.playwrightPath, (ctx) => handlePlaywrightRoute(ctx, resolved)).catch((error) =>
      sendError(res, error),
    );
  });

  await Promise.all([
    listen(electronServer, resolved.electronPort),
    listen(playwrightServer, resolved.playwrightPort),
  ]);

  return {
    electronServer,
    playwrightServer,
    electronUrl: `http://127.0.0.1:${resolved.electronPort}${resolved.electronPath}`,
    playwrightUrl: `http://127.0.0.1:${resolved.playwrightPort}${resolved.playwrightPath}`,
    cdpUrl: `http://127.0.0.1:${resolved.remoteDebuggingPort}`,
    close: async () => {
      await Promise.all([closeServer(electronServer), closeServer(playwrightServer)]);
    },
  };
}

async function handleElectronRoute(ctx: RequestContext, config: RuntimeConfig): Promise<void> {
  const relative = stripBase(ctx.path, config.electronPath);

  if (relative === "/takeover") {
    if (ctx.req.method === "GET") {
      return sendJson(ctx.res, { active: userTakeover });
    }
    if (ctx.req.method === "POST") {
      setUserTakeover(Boolean(ctx.body.active));
      return sendJson(ctx.res, { status: "updated", active: userTakeover });
    }
  }

  if (ctx.req.method === "POST" && relative === "/app/quit") {
    await approve("Quit Electron application", config);
    app.quit();
    return sendJson(ctx.res, { status: "quitting" });
  }

  if (ctx.req.method === "GET" && relative === "/app/isReady") {
    return sendJson(ctx.res, { ready: app.isReady() });
  }

  if (ctx.req.method === "GET" && relative === "/app/version") {
    return sendJson(ctx.res, {
      node: process.versions.node,
      chrome: process.versions.chrome,
      electron: process.versions.electron,
    });
  }

  if (ctx.req.method === "POST" && relative === "/window/create") {
    await approve("Create Electron BrowserWindow", config);
    const body = ctx.body;
    const parent = typeof body.parentId === "number" ? BrowserWindow.fromId(body.parentId) ?? undefined : undefined;
    const options: BrowserWindowConstructorOptions = {
      width: asNumber(body.width),
      height: asNumber(body.height),
      show: typeof body.show === "boolean" ? body.show : true,
      backgroundColor: asString(body.backgroundColor),
      parent,
      modal: typeof body.modal === "boolean" ? body.modal : undefined,
      webPreferences: { partition: config.sessionPartition },
    };
    const win = new BrowserWindow(removeUndefined(options) as BrowserWindowConstructorOptions);
    if (typeof body.url === "string") {
      await win.loadURL(body.url);
    } else if (typeof body.file === "string") {
      await win.loadFile(resolve(body.file));
    }
    return sendJson(ctx.res, { id: win.id }, 201);
  }

  const windowMatch = relative.match(/^\/window\/(\d+)\/([^/]+)$/);
  if (!windowMatch) {
    return sendNotFound(ctx.res);
  }

  const win = requireWindow(Number(windowMatch[1]));
  const action = windowMatch[2];

  if (ctx.req.method === "POST") {
    await approve(`Electron window ${action}`, config);
  }

  if (ctx.req.method === "POST" && action === "loadURL") {
    await win.loadURL(requireString(ctx.body.url, "url"));
    return sendJson(ctx.res, { status: "loaded" });
  }
  if (ctx.req.method === "POST" && action === "loadFile") {
    await win.loadFile(resolve(requireString(ctx.body.file, "file")));
    return sendJson(ctx.res, { status: "loaded" });
  }
  if (ctx.req.method === "POST" && action === "show") {
    win.show();
    return sendJson(ctx.res, { status: "shown" });
  }
  if (ctx.req.method === "POST" && action === "hide") {
    win.hide();
    return sendJson(ctx.res, { status: "hidden" });
  }
  if (ctx.req.method === "POST" && action === "close") {
    win.close();
    return sendJson(ctx.res, { status: "closed" });
  }
  if (ctx.req.method === "POST" && action === "setBackgroundColor") {
    win.setBackgroundColor(requireString(ctx.body.color, "color"));
    return sendJson(ctx.res, { status: "updated" });
  }
  if (ctx.req.method === "GET" && action === "bounds") {
    return sendJson(ctx.res, win.getBounds());
  }
  if (ctx.req.method === "POST" && action === "bounds") {
    win.setBounds({
      x: asNumber(ctx.body.x),
      y: asNumber(ctx.body.y),
      width: asNumber(ctx.body.width),
      height: asNumber(ctx.body.height),
    });
    return sendJson(ctx.res, { status: "updated" });
  }

  return sendNotFound(ctx.res);
}

// One foreground browser: never race a screenshot/snapshot against another action.
let browserQueue: Promise<void> = Promise.resolve();
function handlePlaywrightRoute(ctx: RequestContext, config: RuntimeConfig): Promise<void> {
  const operation = browserQueue.then(() => dispatchPlaywrightRoute(ctx, config));
  browserQueue = operation.catch(() => undefined);
  return operation;
}

async function dispatchPlaywrightRoute(ctx: RequestContext, config: RuntimeConfig): Promise<void> {
  if (userTakeover) {
    throw new Error("User has taken over the browser (HITL takeover active). Wait for the user to give back control before running browser automation.");
  }
  const relative = stripBase(ctx.path, config.playwrightPath);

  if (relative === "/tabs") {
    return handleHostTabs(ctx, config);
  }

  if (ctx.req.method === "POST" && relative === "/navigate") {
    return handleHostNavigate(ctx, config);
  }

  const webContents = activeWebContents();

  if (ctx.req.method === "POST" && relative === "/scroll") {
    await approve(`Browser automation ${relative}`, config);
    const x = Math.round(asNumber(ctx.body.x) ?? 400);
    const y = Math.round(asNumber(ctx.body.y) ?? 300);
    const deltaX = Math.round(asNumber(ctx.body.deltaX) ?? 0);
    const deltaY = Math.round(asNumber(ctx.body.deltaY) ?? -480);
    // Chromium's own input channel, so the page scrolls without taking keyboard focus from the person. The deltas
    // keep sendInputEvent's sign (negative deltaY scrolls down); the DevTools wheel event uses the opposite one.
    await cdp(webContents, "Input.dispatchMouseEvent", { type: "mouseWheel", x, y, deltaX: -deltaX, deltaY: -deltaY });
    return sendJson(ctx.res, { status: "scrolled", x, y, deltaX, deltaY });
  }

  if (ctx.req.method === "GET" && relative === "/session/info") {
    const ses = runtimeSession(config);
    return sendJson(ctx.res, {
      partition: config.sessionPartition,
      persistent: ses.isPersistent(),
      storagePath: ses.getStoragePath(),
      userAgent: ses.getUserAgent(),
      cacheBytes: await ses.getCacheSize(),
      serviceWorkers: ses.serviceWorkers.getAllRunning(),
    });
  }

  if (ctx.req.method === "GET" && relative === "/downloads") {
    return sendJson(ctx.res, [...downloads.values()].map(dlJson));
  }

  if (ctx.req.method === "POST" && relative === "/downloads/arm") {
    await approve("Arm download auto-save", config);
    downloadAutoSaveArmed = ctx.body.enabled !== false;
    return sendJson(ctx.res, { armed: downloadAutoSaveArmed });
  }

  const dlMatch = relative.match(/^\/downloads\/([^/]+)\/(pause|resume|cancel)$/);
  if (ctx.req.method === "POST" && dlMatch) {
    await approve(`Browser download ${dlMatch[2]}`, config);
    const rec = downloads.get(dlMatch[1]!);
    if (!rec) throw new Error(`No download ${dlMatch[1]}`);
    if (dlMatch[2] === "pause") rec.item.pause();
    else if (dlMatch[2] === "resume" && rec.item.canResume()) rec.item.resume();
    else if (dlMatch[2] === "cancel") rec.item.cancel();
    return sendJson(ctx.res, dlJson(rec));
  }

  if (ctx.req.method === "POST" && relative === "/find") {
    await approve(`Browser automation ${relative}`, config);
    const query = requireString(ctx.body.text, "text");
    let onFound: ((_e: Electron.Event, res: Electron.Result) => void) | undefined;
    const result = await withTimeout(
      new Promise<Electron.Result>((resolveFind) => {
        const reqId = webContents.findInPage(query, {
          forward: ctx.body.forward !== false,
          findNext: ctx.body.findNext === true,
          matchCase: ctx.body.matchCase === true,
        });
        onFound = (_e, res) => {
          if (res.requestId === reqId && res.finalUpdate) resolveFind(res);
        };
        webContents.on("found-in-page", onFound);
      }),
      5000,
      "findInPage timed out",
    ).finally(() => {
      if (onFound) webContents.removeListener("found-in-page", onFound);
    });
    return sendJson(ctx.res, {
      matches: result.matches,
      activeMatchOrdinal: result.activeMatchOrdinal,
      selectionArea: result.selectionArea,
    });
  }

  if (ctx.req.method === "DELETE" && relative === "/find") {
    await approve(`Browser automation ${relative}`, config);
    const action =
      ctx.body.action === "keepSelection" || ctx.body.action === "activateSelection"
        ? ctx.body.action
        : "clearSelection";
    webContents.stopFindInPage(action);
    return sendJson(ctx.res, { status: "stopped", action });
  }

  if (ctx.req.method === "POST" && (relative === "/export/pdf" || relative === "/export/mhtml")) {
    await approve(`Browser export ${relative}`, config);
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
      return sendJson(ctx.res, {
        status: "exported",
        mimeType: "application/pdf",
        path,
        bytes: pdf.byteLength,
        url: webContents.getURL(),
      });
    }
    await webContents.savePage(path, "MHTML");
    const info = await stat(path);
    return sendJson(ctx.res, {
      status: "exported",
      mimeType: "multipart/related",
      path,
      bytes: info.size,
      url: webContents.getURL(),
    });
  }

  await ensureCdp(webContents);

  if (ctx.req.method === "GET" && relative === "/snapshot") {
    const mode = ctx.url.searchParams.get("mode");
    if (mode === "ax") {
      return sendJson(ctx.res, {
        status: "success",
        snapshot: await axSnapshot(webContents, asNumber(ctx.url.searchParams.get("limit")) ?? 400),
      });
    }
    if (mode === "dom") {
      return sendJson(ctx.res, { status: "success", snapshot: await domSnapshot(webContents) });
    }
    return sendJson(ctx.res, { status: "success", snapshot: await snapshot(webContents, {
      selector: ctx.url.searchParams.get("selector") || undefined,
      offset: Number(ctx.url.searchParams.get("offset") || 0),
    }) });
  }

  if (ctx.req.method !== "GET") {
    await approve(`Browser automation ${relative}`, config);
  }

  if (ctx.req.method === "POST" && relative === "/click") {
    await cdpClick(webContents, ctx.body);
    await waitForLoad(webContents);
    return sendJson(ctx.res, { status: "clicked", snapshot: await snapshot(activeWebContents()) });
  }

  if (ctx.req.method === "POST" && relative === "/type") {
    await cdpClick(webContents, ctx.body);
    await cdpType(webContents, requireString(ctx.body.text, "text"));
    return sendJson(ctx.res, { status: "typed", snapshot: await snapshot(webContents) });
  }

  if (ctx.req.method === "POST" && relative === "/fill") {
    await cdpClick(webContents, ctx.body);
    await cdpKey(webContents, process.platform === "darwin" ? "Meta+A" : "Control+A");
    await cdpType(webContents, requireString(ctx.body.value, "value"));
    return sendJson(ctx.res, { status: "filled", snapshot: await snapshot(webContents) });
  }

  if (ctx.req.method === "POST" && relative === "/screenshot") {
    requireVisibleActiveTab();
    const format = ctx.body.format === "jpeg" || ctx.body.format === "webp" ? ctx.body.format : "png";
    const quality = format === "png" ? undefined : Math.max(1, Math.min(100, asNumber(ctx.body.quality) ?? 80));
    const element = typeof ctx.body.ref === "string" ? await refBounds(webContents, ctx.body.ref) : undefined;
    const fullPage = !element && ctx.body.fullPage === true;
    // Electron's capturePage also captures a page kept off screen (the host's own agent tabs) without showing it;
    // the DevTools command, which waits for a frame such a page doesn't draw, is left for full-page and WebP shots.
    const result = !fullPage && format !== "webp"
      ? await captureViewport(webContents, element, format, quality)
      : await withTimeout(cdp(webContents, "Page.captureScreenshot", {
        format,
        ...(quality !== undefined ? { quality } : {}),
        fromSurface: true,
        ...(fullPage ? { captureBeyondViewport: true } : {}),
        ...(element
          ? {
              clip: {
                x: element.x + element.scrollX,
                y: element.y + element.scrollY,
                width: Math.max(1, element.width),
                height: Math.max(1, element.height),
                scale: 1,
              },
            }
          : {}),
      }), config.screenshotTimeoutMs, `Screenshot timed out after ${config.screenshotTimeoutMs}ms: the active tab has no visible page surface (its view is not attached to a window, or it is an internal page). Navigate this tab to a website first; do not reconnect.`);
    const image = Buffer.from(String(result.data), "base64");
    const dir = resolve(app.getPath("temp"), "electron-playwright-mcp");
    await mkdir(dir, { recursive: true });
    const ext = format === "jpeg" ? "jpg" : format;
    const path = resolve(dir, `screenshot-${Date.now()}-${randomUUID().slice(0, 8)}.${ext}`);
    await writeFile(path, image);
    const current = ctx.body.includeSnapshot === true ? await snapshot(webContents) : undefined;
    return sendJson(ctx.res, {
      status: "captured",
      mimeType: `image/${format}`,
      path,
      bytes: image.byteLength,
      ...(ctx.body.includeBase64 === true ? { data: String(result.data) } : {}),
      ...(current ? { snapshot: current } : {}),
    });
  }

  if (ctx.req.method === "POST" && relative === "/keypress") {
    const keys = Array.isArray(ctx.body.keys) ? ctx.body.keys : [];
    for (const key of keys) {
      if (typeof key !== "string") continue;
      await cdpKey(webContents, key);
    }
    return sendJson(ctx.res, { status: "pressed", snapshot: await snapshot(webContents) });
  }

  if (ctx.req.method === "POST" && relative === "/mouse/move") {
    const point = await cdpPointFor(webContents, ctx.body);
    await cdp(webContents, "Input.dispatchMouseEvent", { type: "mouseMoved", x: point.x, y: point.y });
    return sendJson(ctx.res, { status: "moved", snapshot: await snapshot(webContents) });
  }

  if (ctx.req.method === "POST" && relative === "/drag") {
    await drag(webContents, ctx.body);
    return sendJson(ctx.res, { status: "dragged", snapshot: await snapshot(webContents) });
  }

  if (ctx.req.method === "POST" && relative === "/run-script") {
    const code = requireString(ctx.body.code, "code");
    const result = await cdp(webContents, "Runtime.evaluate", {
      expression: `(async () => { return await (${code})(window); })()`,
      awaitPromise: true,
      returnByValue: true,
    });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return sendJson(ctx.res, { result: result.result?.value ?? null, snapshot: await snapshot(activeWebContents()) });
  }

  if (ctx.req.method === "GET" && relative === "/network/requests") {
    await ensureCdpNetwork(webContents);
    return sendJson(ctx.res, netByWc.get(webContents) ?? []);
  }

  if (ctx.req.method === "GET" && relative === "/network/body") {
    await ensureCdpNetwork(webContents);
    return sendJson(
      ctx.res,
      await cdp(webContents, "Network.getResponseBody", {
        requestId: requireString(ctx.url.searchParams.get("requestId"), "requestId"),
      }),
    );
  }

  if (ctx.req.method === "GET" && relative === "/console") {
    await ensureCdpNetwork(webContents);
    return sendJson(ctx.res, logsByWc.get(webContents) ?? []);
  }

  if (relative === "/network/mock") {
    if (ctx.req.method === "DELETE") {
      networkMocks = [];
      unhookNetworkEvents(config);
      return sendJson(ctx.res, { status: "cleared" });
    }
    if (ctx.req.method === "POST") {
      networkMocks.push({
        pattern: requireString(ctx.body.pattern, "pattern"),
        status: asNumber(ctx.body.status),
        body: asString(ctx.body.body),
        headers: isRecord(ctx.body.headers) ? stringRecord(ctx.body.headers) : undefined,
      });
      hookNetworkEvents(config);
      return sendJson(ctx.res, { status: "mocked", count: networkMocks.length });
    }
  }

  if (ctx.req.method === "POST" && relative === "/storage/save") {
    await saveStorage(webContents, requireString(ctx.body.path, "path"), config);
    return sendJson(ctx.res, { status: "saved" });
  }

  if (ctx.req.method === "POST" && relative === "/storage/restore") {
    await restoreStorage(webContents, requireString(ctx.body.path, "path"), config);
    return sendJson(ctx.res, { status: "restored" });
  }

  if (relative === "/cookies") {
    const ses = runtimeSession(config);
    if (ctx.req.method === "GET") {
      return sendJson(ctx.res, await ses.cookies.get({}));
    }
    if (ctx.req.method === "POST") {
      const cookie = cookieFromBody(ctx.body, webContents.getURL());
      await ses.cookies.set(cookie);
      return sendJson(ctx.res, { status: "set" });
    }
    if (ctx.req.method === "DELETE") {
      const name = requireString(ctx.body.name, "name");
      const cookies = await ses.cookies.get({ name });
      await Promise.all(cookies.map((cookie) => ses.cookies.remove(cookieUrl(cookie), cookie.name)));
      return sendJson(ctx.res, { status: "deleted" });
    }
  }

  return sendNotFound(ctx.res);
}

async function handle(req: IncomingMessage, res: ServerResponse, basePath: string, route: (ctx: RequestContext) => Promise<void>): Promise<void> {
  const host = req.headers.host ?? "127.0.0.1";
  const url = new URL(req.url ?? "/", `http://${host}`);
  if (!url.pathname.startsWith(basePath)) {
    return sendNotFound(res);
  }
  const body = await readJson(req);
  await route({ req, res, url, path: url.pathname, body });
}

function readConfig(options: ElectronPlaywrightMcpOptions): RuntimeConfig {
  return {
    electronPort: options.electronPort ?? envInt("ELECTRON_PLAYWRIGHT_MCP_ELECTRON_PORT", DEFAULTS.electronPort),
    electronPath: options.electronPath ?? process.env.ELECTRON_PLAYWRIGHT_MCP_ELECTRON_PATH ?? DEFAULTS.electronPath,
    playwrightPort: options.playwrightPort ?? envInt("ELECTRON_PLAYWRIGHT_MCP_PLAYWRIGHT_PORT", DEFAULTS.playwrightPort),
    playwrightPath: options.playwrightPath ?? process.env.ELECTRON_PLAYWRIGHT_MCP_PLAYWRIGHT_PATH ?? DEFAULTS.playwrightPath,
    remoteDebuggingPort: options.remoteDebuggingPort ?? envInt("ELECTRON_PLAYWRIGHT_MCP_CDP_PORT", DEFAULTS.remoteDebuggingPort),
    sessionPartition: options.sessionPartition ?? process.env.ELECTRON_PLAYWRIGHT_MCP_SESSION_PARTITION ?? DEFAULTS.sessionPartition,
    userDataPath: options.userDataPath ?? process.env.ELECTRON_PLAYWRIGHT_MCP_USER_DATA_PATH,
    requireApproval: options.requireApproval ?? process.env.ELECTRON_PLAYWRIGHT_MCP_REQUIRE_APPROVAL !== "false",
    screenshotTimeoutMs: options.screenshotTimeoutMs ?? envInt("ELECTRON_PLAYWRIGHT_MCP_SCREENSHOT_TIMEOUT_MS", 10000),
  };
}

function loadEnv(envFile?: string): void {
  const file = envFile ?? process.env.ELECTRON_PLAYWRIGHT_MCP_ENV_FILE ?? resolve(process.cwd(), ".env");
  let text = "";
  try {
    text = readFileSync(file, "utf8");
  } catch {
    return;
  }
  for (const line of text.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#") || !trimmed.includes("=")) continue;
    const index = trimmed.indexOf("=");
    const key = trimmed.slice(0, index).trim();
    const value = trimmed.slice(index + 1).trim().replace(/^['"]|['"]$/g, "");
    if (!(key in process.env)) process.env[key] = value;
  }
}

let activeWebContentsSupplier: (() => Electron.WebContents) | undefined;
let tabController: TabController | undefined;

export function setActiveWebContentsSupplier(supplier: () => Electron.WebContents): void {
  activeWebContentsSupplier = supplier;
}

export function setTabController(controller: TabController): void {
  tabController = controller;
}

function requireTabController(): TabController {
  if (!tabController) {
    throw new Error("No tab controller is registered. The host app must call setTabController.");
  }
  return tabController;
}

const VALID_SPLIT_POSITIONS = new Set<SplitPanePosition>([
  "left",
  "right",
  "top-left",
  "bottom-left",
  "top-right",
  "bottom-right",
]);
const VALID_SPLIT_LAYOUTS = new Set<SplitLayoutName>(["50-50", "2x1-left", "2x1-right", "2x2"]);

async function handleHostTabs(ctx: RequestContext, config: RuntimeConfig): Promise<void> {
  const tabs = requireTabController();
  const splitExtra = () => (tabs.getSplit ? { split: tabs.getSplit() } : {});
  if (ctx.req.method === "GET") {
    return sendJson(ctx.res, { tabs: tabs.list(), ...splitExtra() });
  }
  if (ctx.req.method !== "POST") {
    return sendNotFound(ctx.res);
  }

  const action = typeof ctx.body.action === "string" ? ctx.body.action : "";
  if (action === "list") {
    return sendJson(ctx.res, { tabs: tabs.list(), ...splitExtra() });
  }
  if (
    action !== "new" &&
    action !== "close" &&
    action !== "select" &&
    action !== "split" &&
    action !== "unsplit"
  ) {
    throw new Error("action must be list, new, close, select, split, or unsplit");
  }

  if (action === "split") {
    if (!tabs.split) {
      throw new Error("Host tab controller does not support split view");
    }
    const rawPosition = asString(ctx.body.position);
    if (rawPosition !== undefined && !VALID_SPLIT_POSITIONS.has(rawPosition as SplitPanePosition)) {
      throw new Error(
        `Invalid split position "${rawPosition}". Horizontal row stacking is not supported; use left, right, top-left, bottom-left, top-right, or bottom-right.`,
      );
    }
    const rawLayout = asString(ctx.body.layout);
    if (rawLayout !== undefined && !VALID_SPLIT_LAYOUTS.has(rawLayout as SplitLayoutName)) {
      throw new Error(
        `Invalid split layout "${rawLayout}". Horizontal row stacking is not supported; use 50-50, 2x1-left, 2x1-right, or 2x2.`,
      );
    }
    const tabIds = Array.isArray(ctx.body.tabIds)
      ? ctx.body.tabIds.filter((entry): entry is string => typeof entry === "string" && entry.length > 0)
      : undefined;
    await approve("Tab split", config);
    const splitResult = tabs.split({
      index: asNumber(ctx.body.index),
      id: asString(ctx.body.id),
      position: rawPosition as SplitPanePosition | undefined,
      layout: rawLayout as SplitLayoutName | undefined,
      tabIds,
    });
    return sendJson(ctx.res, { status: "split", split: splitResult.split, tabs: splitResult.tabs });
  }

  if (action === "unsplit") {
    if (!tabs.unsplit) {
      throw new Error("Host tab controller does not support split view");
    }
    await approve("Tab unsplit", config);
    const unsplitResult = tabs.unsplit({
      index: asNumber(ctx.body.index),
      id: asString(ctx.body.id),
      all: typeof ctx.body.all === "boolean" ? ctx.body.all : undefined,
    });
    return sendJson(ctx.res, { status: "unsplit", split: unsplitResult.split, tabs: unsplitResult.tabs });
  }

  await approve(`Tab ${action}`, config);

  if (action === "new") {
    const created = tabs.create(asString(ctx.body.url));
    return sendJson(ctx.res, { status: "created", index: created.index, tab: created, tabs: tabs.list(), ...splitExtra() }, 201);
  }
  if (action === "select") {
    const selected = tabs.select({ index: asNumber(ctx.body.index), id: asString(ctx.body.id) });
    return sendJson(ctx.res, { status: "selected", index: selected.index, tab: selected, tabs: tabs.list(), ...splitExtra() });
  }
  const closed = tabs.close({ index: asNumber(ctx.body.index), id: asString(ctx.body.id) });
  return sendJson(ctx.res, { status: "closed", tabs: closed.tabs, ...splitExtra() });
}

async function handleHostNavigate(ctx: RequestContext, config: RuntimeConfig): Promise<void> {
  await approve("Tab navigate", config);
  const tabs = requireTabController();
  if (typeof ctx.body.url === "string") {
    tabs.navigate({ url: ctx.body.url });
  } else {
    tabs.navigate({ direction: requireString(ctx.body.direction, "direction") });
  }
  const webContents = activeWebContents();
  await ensureCdp(webContents);
  await waitForLoad(webContents);
  return sendJson(ctx.res, { status: "success", snapshot: await snapshot(webContents) });
}

function activeWindow(): BrowserWindow {
  const focused = BrowserWindow.getFocusedWindow();
  if (focused) return focused;
  const first = BrowserWindow.getAllWindows().find((win) => !win.isDestroyed());
  if (!first) throw new Error("No active Electron BrowserWindow is available.");
  return first;
}

function activeWebContents() {
  if (activeWebContentsSupplier) {
    // Never silently fall back to the React shell when the host supplier fails.
    return activeWebContentsSupplier();
  }
  return activeWindow().webContents;
}

async function ensureCdp(webContents: Electron.WebContents): Promise<void> {
  if (!webContents.debugger.isAttached()) {
    webContents.debugger.attach("1.3");
  }
  await Promise.all([
    cdp(webContents, "Page.enable").catch(() => undefined),
    cdp(webContents, "Runtime.enable").catch(() => undefined),
  ]);
}

function findNetEntry(net: NetEntry[], id: unknown): NetEntry | undefined {
  for (let i = net.length - 1; i >= 0; i--) {
    if (net[i]!.id === id) return net[i];
  }
  return undefined;
}

async function ensureCdpNetwork(webContents: Electron.WebContents): Promise<void> {
  if (cdpListeners.has(webContents)) return;
  const net = netByWc.get(webContents) ?? [];
  const logs = logsByWc.get(webContents) ?? [];
  netByWc.set(webContents, net);
  logsByWc.set(webContents, logs);

  const msg = (_event: Electron.Event, method: string, params: any) => {
    if (method === "Network.requestWillBeSent" && isRecord(params?.request)) {
      pushCapped(net, {
        id: String(params.requestId),
        url: String(params.request.url ?? ""),
        method: String(params.request.method ?? ""),
        resourceType: asString(params.type),
      });
    } else if (method === "Network.responseReceived" && isRecord(params?.response)) {
      const hit = findNetEntry(net, params.requestId);
      if (hit) {
        hit.status = typeof params.response.status === "number" ? params.response.status : undefined;
        hit.mimeType = asString(params.response.mimeType);
      }
    } else if (method === "Network.loadingFailed") {
      const hit = findNetEntry(net, params.requestId);
      if (hit) hit.error = asString(params?.errorText) ?? "failed";
    } else if (method === "Runtime.exceptionThrown" && isRecord(params?.exceptionDetails)) {
      const d = params.exceptionDetails;
      pushCapped(logs, {
        level: "exception",
        text: String(d.exception?.description || d.text || "").slice(0, 2000),
        url: asString(d.url),
        line: asNumber(d.lineNumber),
      });
    }
  };
  const log = (details: Electron.Event<Electron.WebContentsConsoleMessageEventParams>) => {
    pushCapped(logs, {
      level: details.level,
      text: details.message.slice(0, 2000),
      url: details.sourceId,
      line: details.lineNumber,
      frame: details.frame?.url,
    });
  };
  const detach = () => {
    webContents.debugger.removeListener("message", msg);
    webContents.removeListener("console-message", log);
    cdpListeners.delete(webContents);
  };
  webContents.debugger.on("message", msg);
  webContents.debugger.once("detach", detach);
  webContents.on("console-message", log);
  cdpListeners.set(webContents, { msg, detach, log });
  await cdp(webContents, "Network.enable");
}

async function axSnapshot(wc: Electron.WebContents, maxNodes = 400): Promise<Record<string, unknown>> {
  await cdp(wc, "Accessibility.enable").catch(() => undefined);
  const { nodes = [] } = await cdp(wc, "Accessibility.getFullAXTree");
  const filtered = nodes.filter(
    (n: any) => !n.ignored && n.role?.value && n.role.value !== "none" && n.role.value !== "InlineTextBox",
  );
  const cap = Math.max(1, Math.min(2000, Math.round(maxNodes)));
  const compact = filtered.slice(0, cap).map((n: any) => {
    const props = Object.fromEntries(
      (n.properties ?? [])
        .filter((p: any) => p.value?.value !== undefined)
        .map((p: any) => [p.name, p.value.value]),
    );
    return {
      nodeId: n.nodeId,
      backendDOMNodeId: n.backendDOMNodeId,
      role: n.role.value,
      name: String(n.name?.value ?? "").slice(0, 160),
      ...(n.value?.value !== undefined ? { value: String(n.value.value).slice(0, 160) } : {}),
      ...(Object.keys(props).length ? { props } : {}),
    };
  });
  return { url: wc.getURL(), title: wc.getTitle(), mode: "ax", truncated: filtered.length > cap, nodes: compact };
}

async function domSnapshot(wc: Electron.WebContents): Promise<Record<string, unknown>> {
  const raw = await cdp(wc, "DOMSnapshot.captureSnapshot", {
    computedStyles: ["display", "visibility", "opacity"],
    includePaintOrder: true,
    includeDOMRects: true,
  });
  return {
    url: wc.getURL(),
    title: wc.getTitle(),
    mode: "dom",
    stringsCount: raw.strings?.length ?? 0,
    documents: (raw.documents ?? []).map((d: any) => ({
      documentURL: raw.strings?.[d.documentURL],
      nodes: d.nodes?.nodeName?.length ?? 0,
    })),
    snapshot: raw,
  };
}

async function cdp(webContents: Electron.WebContents, method: string, params?: Record<string, unknown>): Promise<any> {
  await ensureDebuggerAttached(webContents);
  return webContents.debugger.sendCommand(method, params);
}

async function ensureDebuggerAttached(webContents: Electron.WebContents): Promise<void> {
  if (!webContents.debugger.isAttached()) {
    webContents.debugger.attach("1.3");
  }
}

async function snapshot(webContents: Electron.WebContents, options: { selector?: string; offset?: number } = {}): Promise<AutomationSnapshot> {
  await waitForLoad(webContents);
  const tab = tabController?.list().find(tab => tab.active);
  if (tab?.url.startsWith("ron://")) throw new Error(`Active tab ${tab.id} is ${tab.url}, an internal Ron page. Navigate this tab to a website or select an existing website tab; do not reconnect.`);
  const offset = options.offset ?? 0;
  if (!Number.isSafeInteger(offset) || offset < 0) throw new Error("offset must be a non-negative integer");
  const result = await cdp(webContents, "Runtime.evaluate", {
    expression: `(() => {
      const root = ${options.selector ? `document.querySelector(${JSON.stringify(options.selector)})` : "document.body"};
      if (!root) throw new Error('No matching snapshot scope');
      const state = window.__ronMcpRefs ||= { prefix: ${JSON.stringify(randomUUID())}, next: 0, refs: new Map(), ids: new WeakMap() };
      for (const [ref, el] of state.refs) if (!el.isConnected) state.refs.delete(ref);
      const visible = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden' && !el.closest('[aria-hidden="true"]');
      const all = [...root.querySelectorAll('a[href],button,input,textarea,select,summary,[role="button"],[role="link"],[role="tab"],[role="menuitem"],[tabindex]')].filter(visible);
      const elements = all.slice(${offset}, ${offset + 60}).map(el => {
        let ref = state.ids.get(el);
        if (!ref) { ref = 'e' + state.prefix + '-' + state.next++; state.ids.set(el, ref); }
        state.refs.set(ref, el);
        const rect = el.getBoundingClientRect();
        return { ref, role: (el.getAttribute('role') || el.tagName.toLowerCase()).slice(0, 40),
          name: (el.getAttribute('aria-label') || el.innerText || el.getAttribute('placeholder') || el.getAttribute('title') || '').trim().slice(0, 160),
          href: el.href ? String(el.href).slice(0, 500) : undefined,
          x: Math.round(rect.x), y: Math.round(rect.y), width: Math.round(rect.width), height: Math.round(rect.height) };
      });
      const text = root.innerText || '';
      return { title: document.title.slice(0, 300), url: location.href, text: text.slice(0, 8000),
        textTruncated: text.length > 8000, elements, nextOffset: all.length > ${offset + 60} ? ${offset + 60} : null };
    })()`,
    returnByValue: true,
  });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  return { ...result.result.value, tab };
}

/** Page.captureScreenshot never settles on a WebContents without a compositor surface (a view the host
 *  has not attached to a window, or an internal host page). Refuse up front with an actionable error. */
function requireVisibleActiveTab(): void {
  const tab = tabController?.list().find(tab => tab.active);
  if (!tab) return;
  if (tab.url.startsWith("ron://") || tab.visible === false) {
    throw new Error(`Active tab ${tab.id} (${tab.url}) has no visible page surface: it is an internal Ron page or its view is not attached to a window. Navigate this tab to a website with browser_navigate or select an existing website tab first; do not reconnect.`);
  }
}

async function captureViewport(
  webContents: Electron.WebContents,
  element: { x: number; y: number; width: number; height: number } | undefined,
  format: "png" | "jpeg",
  quality: number | undefined,
): Promise<{ data: string }> {
  const rect = element
    ? { x: Math.round(element.x), y: Math.round(element.y), width: Math.max(1, Math.round(element.width)), height: Math.max(1, Math.round(element.height)) }
    : undefined;
  const image = await webContents.capturePage(rect, { stayHidden: true });
  return { data: (format === "jpeg" ? image.toJPEG(quality ?? 80) : image.toPNG()).toString("base64") };
}

async function refBounds(webContents: Electron.WebContents, ref: string): Promise<{ x: number; y: number; width: number; height: number; scrollX: number; scrollY: number }> {
  const result = await cdp(webContents, "Runtime.evaluate", {
    expression: `(() => {
      const el = window.__ronMcpRefs?.refs.get(${JSON.stringify(ref)});
      if (!el?.isConnected) throw new Error('Stale or unknown ref; take a scoped snapshot of the current tab, not a reconnect.');
      el.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') throw new Error('Element is hidden; take a new snapshot.');
      const hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
      if (!hit || !(hit === el || el.contains(hit))) throw new Error('Element is obscured; inspect a screenshot before retrying.');
      return { x: r.x, y: r.y, width: r.width, height: r.height, scrollX, scrollY };
    })()`,
    returnByValue: true,
  });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  return result.result.value;
}

async function cdpPointFor(webContents: Electron.WebContents, body: Record<string, unknown>): Promise<{ x: number; y: number }> {
  if (typeof body.ref !== "string") {
    return { x: Number(body.x ?? 0), y: Number(body.y ?? 0) };
  }
  const item = await refBounds(webContents, body.ref);
  return {
    x: Math.round(item.x + item.width / 2 + Number(body.x ?? 0)),
    y: Math.round(item.y + item.height / 2 + Number(body.y ?? 0)),
  };
}

function nativeClick(wc: Electron.WebContents, x: number, y: number, button: "left" | "right" | "middle" = "left"): void {
  wc.focus();
  wc.sendInputEvent({ type: "mouseMove", x, y });
  wc.sendInputEvent({ type: "mouseDown", x, y, button, clickCount: 1 });
  wc.sendInputEvent({ type: "mouseUp", x, y, button, clickCount: 1 });
}

async function cdpClick(webContents: Electron.WebContents, body: Record<string, unknown>): Promise<void> {
  const point = await cdpPointFor(webContents, body);
  try {
    await cdp(webContents, "Input.dispatchMouseEvent", { type: "mouseMoved", x: point.x, y: point.y });
    await cdp(webContents, "Input.dispatchMouseEvent", { type: "mousePressed", x: point.x, y: point.y, button: "left", clickCount: 1 });
    await cdp(webContents, "Input.dispatchMouseEvent", { type: "mouseReleased", x: point.x, y: point.y, button: "left", clickCount: 1 });
  } catch (error) {
    const win = BrowserWindow.getFocusedWindow();
    if (!win || win.isDestroyed()) throw error;
    nativeClick(webContents, Math.round(point.x), Math.round(point.y));
  }
}

async function cdpType(webContents: Electron.WebContents, text: string): Promise<void> {
  await cdp(webContents, "Input.insertText", { text });
}

async function cdpKey(webContents: Electron.WebContents, key: string): Promise<void> {
  const normalized = normalizeKey(key);
  await cdp(webContents, "Input.dispatchKeyEvent", {
    type: "keyDown",
    key: normalized.key,
    code: normalized.code,
    windowsVirtualKeyCode: normalized.windowsVirtualKeyCode,
    nativeVirtualKeyCode: normalized.windowsVirtualKeyCode,
    modifiers: normalized.modifiers,
  });
  await cdp(webContents, "Input.dispatchKeyEvent", {
    type: "keyUp",
    key: normalized.key,
    code: normalized.code,
    windowsVirtualKeyCode: normalized.windowsVirtualKeyCode,
    nativeVirtualKeyCode: normalized.windowsVirtualKeyCode,
    modifiers: normalized.modifiers,
  });
}

async function drag(webContents: Electron.WebContents, body: Record<string, unknown>): Promise<void> {
  const source = await cdpPointFor(webContents, { ref: body.sourceRef });
  const target = typeof body.targetRef === "string" ? await cdpPointFor(webContents, { ref: body.targetRef }) : body.targetCoordinates as { x: number; y: number };
  await cdp(webContents, "Input.dispatchMouseEvent", { type: "mouseMoved", x: source.x, y: source.y });
  await cdp(webContents, "Input.dispatchMouseEvent", { type: "mousePressed", button: "left", x: source.x, y: source.y, clickCount: 1 });
  await cdp(webContents, "Input.dispatchMouseEvent", { type: "mouseMoved", x: target.x, y: target.y });
  await cdp(webContents, "Input.dispatchMouseEvent", { type: "mouseReleased", button: "left", x: target.x, y: target.y, clickCount: 1 });
}

async function saveStorage(webContents: Electron.WebContents, filePath: string, config: RuntimeConfig): Promise<void> {
  const cookies = await runtimeSession(config).cookies.get({});
  const raw = await webContents.executeJavaScript(
    "JSON.stringify({ localStorage: Object.fromEntries(Object.entries(localStorage)), sessionStorage: Object.fromEntries(Object.entries(sessionStorage)) })",
  );
  const parsed = JSON.parse(raw) as { localStorage?: Record<string, unknown>; sessionStorage?: Record<string, unknown> };
  mkdirSync(dirname(resolve(filePath)), { recursive: true });
  writeFileSync(
    resolve(filePath),
    JSON.stringify({ cookies, localStorage: parsed.localStorage ?? {}, sessionStorage: parsed.sessionStorage ?? {} }, null, 2),
  );
}

async function restoreStorage(webContents: Electron.WebContents, filePath: string, config: RuntimeConfig): Promise<void> {
  const state = JSON.parse(readFileSync(resolve(filePath), "utf8"));
  if (Array.isArray(state.cookies)) {
    await Promise.all(state.cookies.map((cookie: Cookie) => runtimeSession(config).cookies.set({ ...cookie, url: cookieUrl(cookie) })));
  }
  if (state.localStorage && typeof state.localStorage === "object") {
    await webContents.executeJavaScript(`
      (() => {
        const state = ${JSON.stringify(state.localStorage)};
        for (const [key, value] of Object.entries(state)) localStorage.setItem(key, String(value));
      })()
    `);
  }
  if (state.sessionStorage && typeof state.sessionStorage === "object") {
    await webContents.executeJavaScript(`
      (() => {
        const state = ${JSON.stringify(state.sessionStorage)};
        for (const [key, value] of Object.entries(state)) sessionStorage.setItem(key, String(value));
      })()
    `);
  }
}

async function approve(summary: string, config: RuntimeConfig): Promise<void> {
  if (!config.requireApproval) return;
  const focused = BrowserWindow.getFocusedWindow();
  const options: MessageBoxOptions = {
    type: "warning",
    buttons: ["Approve", "Reject"],
    defaultId: 1,
    cancelId: 1,
    message: "Browser Automation Approval Required",
    detail: summary,
    noLink: true,
  };
  const result = focused ? await dialog.showMessageBox(focused, options) : await dialog.showMessageBox(options);
  if (result.response !== 0) throw new Error(`Rejected: ${summary}`);
}

function hookNetworkEvents(config: RuntimeConfig): void {
  if (networkHooksInstalled || networkMocks.length === 0) return;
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

function unhookNetworkEvents(config: RuntimeConfig): void {
  if (!networkHooksInstalled) return;
  networkHooksInstalled = false;
  const ses = runtimeSession(config);
  ses.protocol.unhandle("https");
  ses.protocol.unhandle("http");
}

function hookDownloads(config: RuntimeConfig): void {
  if (downloadsHookInstalled) return;
  downloadsHookInstalled = true;
  const dir = resolve(app.getPath("downloads"), "ren-agent");
  runtimeSession(config).on("will-download", (_e, item) => {
    const id = randomUUID().slice(0, 12);
    const safeName = item.getFilename().replace(/[^a-zA-Z0-9._-]/g, "_").slice(0, 120) || `download-${id}`;
    const autoSave = process.env.RON_CLOUD_BROWSER === "1" || downloadAutoSaveArmed;
    let savePath = item.getSavePath();
    if (autoSave) {
      savePath = resolve(dir, `${id}-${safeName}`);
      item.setSavePath(savePath);
      if (process.env.RON_CLOUD_BROWSER !== "1") downloadAutoSaveArmed = false;
    }
    const rec: DownloadRecord = {
      id,
      item,
      filename: safeName,
      savePath,
      mimeType: item.getMimeType(),
      urlChain: item.getURLChain(),
      etag: item.getETag(),
      state: item.getState(),
      receivedBytes: 0,
      totalBytes: item.getTotalBytes(),
      bytesPerSec: 0,
      canResume: false,
    };
    const sync = (state: string) => {
      Object.assign(rec, {
        state,
        savePath: item.getSavePath() || rec.savePath,
        receivedBytes: item.getReceivedBytes(),
        totalBytes: item.getTotalBytes(),
        bytesPerSec: item.getCurrentBytesPerSecond(),
        canResume: item.canResume(),
      });
    };
    downloads.set(id, rec);
    item.on("updated", (_ev, state) => sync(state));
    item.once("done", (_ev, state) => sync(state));
    if (downloads.size > 100) {
      const oldest = downloads.keys().next().value;
      if (oldest !== undefined) downloads.delete(oldest);
    }
  });
}

function runtimeSession(config: RuntimeConfig) {
  return config.sessionPartition ? session.fromPartition(config.sessionPartition) : session.defaultSession;
}

const SAME_SITE_MAP: Record<string, Electron.CookiesSetDetails["sameSite"]> = {
  Strict: "strict",
  Lax: "lax",
  None: "no_restriction",
  strict: "strict",
  lax: "lax",
  no_restriction: "no_restriction",
  unspecified: "unspecified",
};

function cookieFromBody(body: Record<string, unknown>, currentUrl: string): Electron.CookiesSetDetails {
  const name = requireString(body.name, "name");
  const value = requireString(body.value, "value");
  const domain = asString(body.domain);
  const path = asString(body.path) ?? "/";
  const sameSite = typeof body.sameSite === "string" ? SAME_SITE_MAP[body.sameSite] : undefined;
  return {
    url: domain ? `https://${domain.replace(/^\./, "")}${path}` : currentUrl,
    name,
    value,
    domain,
    path,
    secure: typeof body.secure === "boolean" ? body.secure : sameSite === "no_restriction" ? true : undefined,
    httpOnly: typeof body.httpOnly === "boolean" ? body.httpOnly : undefined,
    sameSite,
    expirationDate: typeof body.expires === "number" ? body.expires : undefined,
  };
}

function cookieUrl(cookie: Cookie): string {
  return `${cookie.secure ? "https" : "http"}://${String(cookie.domain).replace(/^\./, "")}${cookie.path || "/"}`;
}

function requireWindow(id: number): BrowserWindow {
  const win = BrowserWindow.fromId(id);
  if (!win) throw new Error(`No BrowserWindow found for id ${id}`);
  return win;
}

function withTimeout<T>(promise: Promise<T>, ms: number, message: string): Promise<T> {
  let timer: NodeJS.Timeout | undefined;
  const deadline = new Promise<never>((_, reject) => { timer = setTimeout(() => reject(new Error(message)), ms); });
  return Promise.race([promise, deadline]).finally(() => { if (timer) clearTimeout(timer); });
}

async function waitForLoad(webContents: Electron.WebContents): Promise<void> {
  // Input dispatch resolves before navigation/window.open is necessarily started.
  await new Promise(resolveWait => setTimeout(resolveWait, 150));
  if (!webContents.isLoading() || (await mainDocumentComplete(webContents))) return;

  await new Promise<void>((resolveWait, rejectWait) => {
    let settled = false;
    const finish = (err?: Error) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      clearInterval(probe);
      webContents.removeListener("did-stop-loading", onStop);
      webContents.removeListener("did-finish-load", onStop);
      webContents.removeListener("did-fail-load", onStop);
      if (err) rejectWait(err);
      else resolveWait();
    };
    const onStop = () => finish();
    const timer = setTimeout(
      () => finish(new Error(`Navigation still loading at ${webContents.getURL()}; inspect the current tab before retrying, do not reconnect.`)),
      15000,
    );
    const probe = setInterval(() => {
      if (!webContents.isLoading()) {
        finish();
        return;
      }
      void mainDocumentComplete(webContents).then((done) => {
        if (done) finish();
      });
    }, 250);
    webContents.once("did-stop-loading", onStop);
    webContents.once("did-finish-load", onStop);
    webContents.once("did-fail-load", onStop);
  });
}

/** isLoading() and isLoadingMainFrame() stay true while ad/tracker iframes keep loading after the page
 *  has loaded. The page is ready once no main-frame navigation awaits its response and its document is complete. */
async function mainDocumentComplete(webContents: Electron.WebContents): Promise<boolean> {
  if (webContents.isWaitingForResponse()) return false;
  const state = await withTimeout(
    cdp(webContents, "Runtime.evaluate", { expression: "document.readyState", returnByValue: true }),
    1000, "readyState probe timed out",
  ).catch(() => undefined);
  return state?.result?.value === "complete";
}

function listen(server: Server, port: number): Promise<void> {
  return new Promise((resolveListen, reject) => {
    server.once("error", reject);
    server.listen(port, "127.0.0.1", () => resolveListen());
  });
}

function closeServer(server: Server): Promise<void> {
  return new Promise((resolveClose, reject) => server.close((error) => (error ? reject(error) : resolveClose())));
}

async function readJson(req: IncomingMessage): Promise<Record<string, unknown>> {
  if (req.method === "GET" || req.method === "HEAD") return {};
  const chunks: Buffer[] = [];
  for await (const chunk of req) chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
  const text = Buffer.concat(chunks).toString("utf8").trim();
  if (!text) return {};
  return JSON.parse(text);
}

function sendJson(res: ServerResponse, body: unknown, status = 200): void {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
}

function sendError(res: ServerResponse, error: unknown): void {
  const message = error instanceof Error ? error.message : String(error);
  sendJson(res, { error: message }, message.startsWith("No ") ? 404 : 400);
}

function sendNotFound(res: ServerResponse): void {
  sendJson(res, { error: "Not found" }, 404);
}

function stripBase(pathname: string, basePath: string): string {
  const stripped = pathname.slice(basePath.length);
  return stripped.length ? stripped : "/";
}

function requireString(value: unknown, name: string): string {
  if (typeof value !== "string" || value.length === 0) throw new Error(`Missing required string: ${name}`);
  return value;
}

function asString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

function asNumber(value: unknown): number | undefined {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : undefined;
  }
  return undefined;
}

function envInt(name: string, fallback: number): number {
  const raw = process.env[name];
  if (!raw) return fallback;
  const parsed = Number(raw);
  return Number.isInteger(parsed) ? parsed : fallback;
}

function removeUndefined<T extends object>(value: T): Partial<T> {
  return Object.fromEntries(Object.entries(value).filter(([, entry]) => entry !== undefined)) as Partial<T>;
}

function isRuntimeConfig(config: RuntimeConfig | ElectronPlaywrightMcpOptions): config is RuntimeConfig {
  return typeof (config as RuntimeConfig).electronPath === "string" && typeof (config as RuntimeConfig).playwrightPath === "string";
}

function normalizeKey(key: string): { key: string; code: string; windowsVirtualKeyCode: number; modifiers: number } {
  const parts = key.split("+");
  const base = parts.at(-1) || key;
  const modifiers =
    (parts.includes("Alt") ? 1 : 0) |
    (parts.includes("Control") || parts.includes("Ctrl") ? 2 : 0) |
    (parts.includes("Meta") || parts.includes("Command") || parts.includes("Cmd") ? 4 : 0) |
    (parts.includes("Shift") ? 8 : 0);
  const table: Record<string, { code: string; vk: number }> = {
    Enter: { code: "Enter", vk: 13 },
    Tab: { code: "Tab", vk: 9 },
    Escape: { code: "Escape", vk: 27 },
    Backspace: { code: "Backspace", vk: 8 },
    Delete: { code: "Delete", vk: 46 },
    ArrowLeft: { code: "ArrowLeft", vk: 37 },
    ArrowUp: { code: "ArrowUp", vk: 38 },
    ArrowRight: { code: "ArrowRight", vk: 39 },
    ArrowDown: { code: "ArrowDown", vk: 40 },
  };
  const mapped = table[base];
  if (mapped) return { key: base, code: mapped.code, windowsVirtualKeyCode: mapped.vk, modifiers };
  const upper = base.length === 1 ? base.toUpperCase() : base;
  return {
    key: base,
    code: base.length === 1 ? `Key${upper}` : base,
    windowsVirtualKeyCode: base.length === 1 ? upper.charCodeAt(0) : 0,
    modifiers,
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function stringRecord(value: Record<string, unknown>): Record<string, string> {
  return Object.fromEntries(Object.entries(value).filter(([, entry]) => typeof entry === "string")) as Record<string, string>;
}
