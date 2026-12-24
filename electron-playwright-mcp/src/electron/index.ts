import { app, BrowserWindow, dialog, session, webContents as electronWebContents, type BrowserWindowConstructorOptions, type Cookie, type MessageBoxOptions } from "electron";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { mkdirSync, readFileSync } from "node:fs";
import { mkdir, readFile, stat, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { URL } from "node:url";
import { randomUUID } from "node:crypto";
import { chromium, type Browser, type Page } from "playwright-core";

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

const DEFAULTS = {
  electronPort: 3000,
  electronPath: "/electron",
  playwrightPort: 8931,
  playwrightPath: "/mcp",
  remoteDebuggingPort: 9222,
  sessionPartition: "persist:default",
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
let downloadsHookInstalled = false;
let downloadAutoSaveArmed = false;
const downloads = new Map<string, DownloadRecord>();
const dlJson = ({ item: _item, ...rest }: DownloadRecord) => rest;
/** The text each page is being searched for; a follow-up request on a page with no search never answers. */
const searches = new WeakMap<Electron.WebContents, string>();
let userTakeover = false;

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
    const starts = ctx.body.findNext !== false || searches.get(webContents) !== query;
    if (!searches.has(webContents)) webContents.once("did-navigate", () => searches.delete(webContents));
    searches.set(webContents, query);
    const result = await new Promise<Electron.Result>((resolveFind) => {
      const reqId = webContents.findInPage(query, {
        forward: ctx.body.forward !== false,
        findNext: starts,
        matchCase: ctx.body.matchCase === true,
      });
      onFound = (_e, res) => {
        if (res.requestId === reqId && res.finalUpdate) resolveFind(res);
      };
      webContents.on("found-in-page", onFound);
    }).finally(() => {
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
    if (searches.has(webContents)) searches.set(webContents, "");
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

  const page = await pageFor(webContents, config);

  if (ctx.req.method === "GET" && relative === "/snapshot") {
    // The raw accessibility tree and DOM come from Chrome's own DevTools commands through Playwright's CDP session
    // (playwright.dev/docs/api/class-cdpsession).
    const mode = ctx.url.searchParams.get("mode");
    if (mode === "ax" || mode === "dom") {
      const session = await page.context().newCDPSession(page);
      try {
        const raw = mode === "ax"
          ? await session.send("Accessibility.getFullAXTree")
          : await session.send("DOMSnapshot.captureSnapshot", {
            computedStyles: ["display", "visibility", "opacity"],
            includePaintOrder: true,
            includeDOMRects: true,
          });
        return sendJson(ctx.res, { status: "success", url: page.url(), title: await page.title(), mode, snapshot: raw });
      } finally {
        await session.detach();
      }
    }
    const offset = ctx.url.searchParams.get("offset");
    if (offset !== null) {
      const start = Number(offset);
      if (!Number.isSafeInteger(start) || start < 0) throw new Error("offset must be a non-negative integer");
      // The page's controls 60 at a time, each as Playwright's own snapshot of it. A ref resolves against the latest snapshot
      // of its frame (playwright.dev/docs/api/class-page#page-get-by-ref), so the scope's snapshot is taken last.
      const selector = ctx.url.searchParams.get("selector");
      const scope = selector ? page.locator(selector) : page;
      const controls = await scope.locator(CONTROLS).filter({ visible: true }).all();
      const elements: string[] = [];
      for (const control of controls.slice(start, start + 60)) elements.push(await control.ariaSnapshot({ mode: "ai" }));
      await scope.ariaSnapshot({ mode: "ai" });
      return sendJson(ctx.res, {
        url: page.url(),
        title: await page.title(),
        elements,
        nextOffset: controls.length > start + 60 ? start + 60 : null,
      });
    }
    const target = ctx.url.searchParams.get("target");
    const depth = ctx.url.searchParams.get("depth");
    return sendJson(ctx.res, await snapshot(page, {
      target: target || undefined,
      selector: ctx.url.searchParams.get("selector") || undefined,
      depth: depth ? Number(depth) : undefined,
      boxes: ctx.url.searchParams.get("boxes") === "true",
    }));
  }

  if (ctx.req.method === "GET" && relative === "/network/requests") {
    const requests = await page.requests();
    return sendJson(ctx.res, await Promise.all(requests.map(async (request, id) => {
      const response = request.existingResponse();
      return {
        id: String(id),
        url: request.url(),
        method: request.method(),
        resourceType: request.resourceType(),
        ...(response ? { status: response.status(), mimeType: response.headers()["content-type"] } : {}),
        ...(request.failure() ? { error: request.failure()!.errorText } : {}),
      };
    })));
  }

  if (ctx.req.method === "GET" && relative === "/network/body") {
    const id = Number(requireString(ctx.url.searchParams.get("requestId"), "requestId"));
    const request = (await page.requests())[id];
    if (!request) throw new Error(`No request ${id}; list the requests again.`);
    const response = await request.response();
    if (!response) throw new Error(`Request ${id} has no response.`);
    const body = await response.body();
    const text = /^(text\/|application\/(json|xml|javascript))/.test(response.headers()["content-type"] ?? "");
    return sendJson(ctx.res, { body: text ? body.toString("utf8") : body.toString("base64"), base64Encoded: !text });
  }

  if (ctx.req.method === "GET" && relative === "/console") {
    const messages = (await page.consoleMessages()).map((message) => ({
      level: message.type(),
      text: message.text(),
      url: message.location().url,
      line: message.location().lineNumber,
    }));
    const errors = (await page.pageErrors()).map((error) => ({ level: "exception", text: error.stack || error.message }));
    return sendJson(ctx.res, [...messages, ...errors]);
  }

  if (ctx.req.method !== "GET") {
    await approve(`Browser automation ${relative}`, config);
  }

  if (ctx.req.method === "POST" && relative === "/click") {
    if (typeof ctx.body.ref === "string") {
      await page.getByRef(ctx.body.ref).click({
        button: ctx.body.button === "right" || ctx.body.button === "middle" ? ctx.body.button : "left",
        ...(ctx.body.doubleClick === true ? { clickCount: 2 } : {}),
      });
    } else {
      await page.mouse.click(requireNumber(ctx.body.x, "x"), requireNumber(ctx.body.y, "y"));
    }
    return sendJson(ctx.res, { status: "clicked", ...(await snapshot(await pageFor(activeWebContents(), config))) });
  }

  if (ctx.req.method === "POST" && relative === "/type") {
    const field = page.getByRef(requireString(ctx.body.ref, "ref"));
    const text = requireString(ctx.body.text, "text");
    if (ctx.body.slowly === true) await field.pressSequentially(text);
    else await field.fill(text);
    if (ctx.body.submit === true) await field.press("Enter");
    return sendJson(ctx.res, { status: "typed", ...(await snapshot(page)) });
  }

  if (ctx.req.method === "POST" && relative === "/fill") {
    await page.getByRef(requireString(ctx.body.ref, "ref")).fill(requireString(ctx.body.value, "value"));
    return sendJson(ctx.res, { status: "filled", ...(await snapshot(page)) });
  }

  if (ctx.req.method === "POST" && relative === "/screenshot") {
    requireVisibleActiveTab();
    const format = ctx.body.format === "jpeg" || ctx.body.format === "webp" ? ctx.body.format : "png";
    const quality = format === "png" ? undefined : asNumber(ctx.body.quality);
    const element = typeof ctx.body.ref === "string" ? page.getByRef(ctx.body.ref) : undefined;
    // Electron's capturePage draws a page kept off screen (Oubli's own agent tabs) without showing it; Playwright's
    // viewport screenshot waits for a frame such a page does not draw, so Playwright takes full pages, and WebP, which
    // Electron's NativeImage has no encoder for (electronjs.org/docs/latest/api/native-image).
    let image: Buffer;
    if (format === "webp") {
      image = element
        ? await element.screenshot({ type: format, quality, timeout: config.screenshotTimeoutMs })
        : await page.screenshot({ type: format, quality, fullPage: ctx.body.fullPage === true, timeout: config.screenshotTimeoutMs });
    } else if (!element && ctx.body.fullPage === true) {
      image = await page.screenshot({ type: format, quality, fullPage: true, timeout: config.screenshotTimeoutMs });
    } else {
      if (element) await element.scrollIntoViewIfNeeded();
      const box = element ? await element.boundingBox() : null;
      if (element && !box) throw new Error("Element is not visible; take a new snapshot.");
      const shot = await webContents.capturePage(box ? {
        x: Math.round(box.x), y: Math.round(box.y), width: Math.max(1, Math.round(box.width)), height: Math.max(1, Math.round(box.height)),
      } : undefined, { stayHidden: true });
      if (shot.isEmpty()) throw new Error("The active tab has no visible page surface. Navigate this tab to a website first; do not reconnect.");
      image = format === "jpeg" ? shot.toJPEG(quality ?? 100) : shot.toPNG();
    }
    const dir = resolve(app.getPath("temp"), "electron-playwright-mcp");
    await mkdir(dir, { recursive: true });
    const path = resolve(dir, `screenshot-${Date.now()}-${randomUUID().slice(0, 8)}.${format === "jpeg" ? "jpg" : format}`);
    await writeFile(path, image);
    return sendJson(ctx.res, {
      status: "captured",
      mimeType: `image/${format}`,
      path,
      bytes: image.byteLength,
      ...(ctx.body.includeBase64 === true ? { data: image.toString("base64") } : {}),
      ...(ctx.body.includeSnapshot === true ? await snapshot(page) : {}),
    });
  }

  if (ctx.req.method === "POST" && relative === "/keypress") {
    const keys = Array.isArray(ctx.body.keys) ? ctx.body.keys : [];
    for (const key of keys) {
      if (typeof key === "string") await page.keyboard.press(key);
    }
    return sendJson(ctx.res, { status: "pressed", ...(await snapshot(page)) });
  }

  if (ctx.req.method === "POST" && relative === "/mouse/move") {
    if (typeof ctx.body.ref === "string") await page.getByRef(ctx.body.ref).hover();
    else await page.mouse.move(requireNumber(ctx.body.x, "x"), requireNumber(ctx.body.y, "y"));
    return sendJson(ctx.res, { status: "moved", ...(await snapshot(page)) });
  }

  if (ctx.req.method === "POST" && relative === "/drag") {
    const source = page.getByRef(requireString(ctx.body.sourceRef, "sourceRef"));
    if (typeof ctx.body.targetRef === "string") {
      await source.dragTo(page.getByRef(ctx.body.targetRef));
    } else {
      const target = isRecord(ctx.body.targetCoordinates) ? ctx.body.targetCoordinates : {};
      await source.hover();
      await page.mouse.down();
      await page.mouse.move(requireNumber(target.x, "targetCoordinates.x"), requireNumber(target.y, "targetCoordinates.y"));
      await page.mouse.up();
    }
    return sendJson(ctx.res, { status: "dragged", ...(await snapshot(page)) });
  }

  if (ctx.req.method === "POST" && relative === "/scroll") {
    if (ctx.body.x !== undefined || ctx.body.y !== undefined) {
      await page.mouse.move(requireNumber(ctx.body.x, "x"), requireNumber(ctx.body.y, "y"));
    }
    const deltaX = asNumber(ctx.body.deltaX) ?? 0;
    const deltaY = requireNumber(ctx.body.deltaY, "deltaY");
    await page.mouse.wheel(deltaX, deltaY);
    return sendJson(ctx.res, { status: "scrolled", deltaX, deltaY });
  }

  if (ctx.req.method === "POST" && relative === "/run-script") {
    const code = requireString(ctx.body.code, "code");
    const result: unknown = await page.evaluate(`(async () => await (${code})(window))()`);
    return sendJson(ctx.res, { result: result ?? null, ...(await snapshot(await pageFor(activeWebContents(), config))) });
  }

  if (relative === "/network/mock") {
    if (ctx.req.method === "DELETE") {
      await page.unrouteAll();
      return sendJson(ctx.res, { status: "cleared" });
    }
    if (ctx.req.method === "POST") {
      const status = asNumber(ctx.body.status);
      const body = asString(ctx.body.body);
      const headers = isRecord(ctx.body.headers) ? stringRecord(ctx.body.headers) : undefined;
      await page.route(requireString(ctx.body.pattern, "pattern"), (route) => route.fulfill({ status, body, headers }));
      return sendJson(ctx.res, { status: "mocked" });
    }
  }

  // Sign-ins: cookies through Electron's own session cookies (electronjs.org/docs/latest/api/cookies), local and session
  // storage through Playwright's page.localStorage and page.sessionStorage (playwright.dev/docs/api/class-page#page-local-storage)
  // for every site open in a tab, the person's included.
  if (ctx.req.method === "POST" && relative === "/storage/save") {
    const browser = await playwright(config);
    const origins = new Map<string, { origin: string; localStorage: StorageItem[]; sessionStorage: StorageItem[] }>();
    for (const open of browser.contexts().flatMap((context) => context.pages())) {
      const { origin } = new URL(open.url());
      if (origin === "null" || origins.has(origin)) continue;
      origins.set(origin, { origin, localStorage: await open.localStorage.items(), sessionStorage: await open.sessionStorage.items() });
    }
    const state = { cookies: await webContents.session.cookies.get({}), origins: [...origins.values()] };
    await writeFile(resolve(requireString(ctx.body.path, "path")), JSON.stringify(state));
    return sendJson(ctx.res, { status: "saved", origins: [...origins.keys()] });
  }

  if (ctx.req.method === "POST" && relative === "/storage/restore") {
    // Electron's cookies.set adds or replaces one cookie, and setItem one key, leaving the person's other sign-ins in place.
    const state = JSON.parse(await readFile(resolve(requireString(ctx.body.path, "path")), "utf8")) as {
      cookies: Cookie[];
      origins: { origin: string; localStorage: StorageItem[]; sessionStorage?: StorageItem[] }[];
    };
    for (const { domain, hostOnly, session: _session, ...cookie } of state.cookies) {
      const host = (domain ?? "").replace(/^\./, "");
      await webContents.session.cookies.set({
        ...cookie,
        url: `${cookie.secure ? "https" : "http"}://${host}${cookie.path ?? "/"}`,
        ...(hostOnly ? {} : { domain }),
      });
    }
    const browser = await playwright(config);
    for (const open of browser.contexts().flatMap((context) => context.pages())) {
      const saved = state.origins.find((entry) => entry.origin === new URL(open.url()).origin);
      for (const { name, value } of saved?.localStorage ?? []) await open.localStorage.setItem(name, value);
      for (const { name, value } of saved?.sessionStorage ?? []) await open.sessionStorage.setItem(name, value);
    }
    return sendJson(ctx.res, { status: "restored" });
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
  // Oubli's tab bar picks the tab: the agent's own one goes to the address, one of the person's stays put and a new
  // agent tab opens. Playwright then waits for that page's main-frame load event.
  const current = tabs.list().find((tab) => tab.active);
  const samePage = current?.owner === "agent" || (current !== undefined && typeof ctx.body.url !== "string");
  const loaded = samePage ? (await pageFor(activeWebContents(), config)).waitForEvent("load") : undefined;
  if (typeof ctx.body.url === "string") {
    tabs.navigate({ url: ctx.body.url });
  } else {
    tabs.navigate({ direction: requireString(ctx.body.direction, "direction") });
  }
  const page = await pageFor(activeWebContents(), config);
  if (loaded) await loaded;
  else await page.waitForURL((url) => url.href !== "about:blank", { waitUntil: "load" });
  return sendJson(ctx.res, { status: "success", ...(await snapshot(page)) });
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

/** Playwright attached to this app over its own DevTools port (playwright.dev/docs/api/class-browsertype#browser-type-connect-over-cdp). */
let connection: Promise<Browser> | undefined;
function playwright(config: RuntimeConfig): Promise<Browser> {
  connection ??= chromium.connectOverCDP(`http://127.0.0.1:${config.remoteDebuggingPort}`).then((browser) => {
    browser.on("disconnected", () => { connection = undefined; });
    // Playwright dismisses every dialog unless a listener is present (playwright.dev/docs/dialogs): with one, a question
    // on the person's own tab stays for the person to answer. Oubli's own tabs have dialogs turned off.
    for (const context of browser.contexts()) context.on("dialog", () => undefined);
    return browser;
  }, (error: unknown) => {
    connection = undefined;
    throw error;
  });
  return connection;
}

/** The Playwright page of a tab, found with Electron's own lookup from a DevTools target to its WebContents
 *  (electronjs.org/docs/latest/api/web-contents#webcontentsfromdevtoolstargetidtargetid), as Playwright's own
 *  Electron support does. */
const pages = new WeakMap<Electron.WebContents, Page>();
const matched = new WeakSet<Page>();
async function pageFor(tab: Electron.WebContents, config: RuntimeConfig): Promise<Page> {
  const known = pages.get(tab);
  if (known && !known.isClosed()) return known;
  const browser = await playwright(config);
  for (;;) {
    // A tab opened a moment ago reaches Playwright as its next page. The wait starts before the known pages are read,
    // so a page that arrives while they are read is not missed.
    const next = Promise.race(browser.contexts().map((context) => context.waitForEvent("page")));
    next.catch(() => undefined);
    for (const page of browser.contexts().flatMap((context) => context.pages())) {
      if (matched.has(page)) continue;
      try {
        const session = await page.context().newCDPSession(page);
        const { targetInfo } = await session.send("Target.getTargetInfo");
        await session.detach();
        const owner = electronWebContents.fromDevToolsTargetId(targetInfo.targetId);
        matched.add(page);
        if (owner) pages.set(owner, page);
      } catch (error) {
        // A tab closed a moment ago can still be listed; it has no target to ask.
        if (!page.isClosed()) throw error;
      }
    }
    const found = pages.get(tab);
    if (found && !found.isClosed()) return found;
    await next;
  }
}

type StorageItem = { name: string; value: string };

const CONTROLS = 'a[href],button,input,textarea,select,summary,[role="button"],[role="link"],[role="tab"],[role="menuitem"],[tabindex]';

async function snapshot(page: Page, options: { target?: string; selector?: string; depth?: number; boxes?: boolean } = {}) {
  const tab = tabController?.list().find((entry) => entry.active);
  if (tab?.url.startsWith("ron://")) throw new Error(`Active tab ${tab.id} is ${tab.url}, an internal Ron page. Navigate this tab to a website or select an existing website tab; do not reconnect.`);
  const scope = options.target ? page.getByRef(options.target) : options.selector ? page.locator(options.selector) : page;
  return {
    url: page.url(),
    title: await page.title(),
    ...(tab ? { tab } : {}),
    snapshot: await scope.ariaSnapshot({ mode: "ai", depth: options.depth, boxes: options.boxes }),
  };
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

function requireNumber(value: unknown, name: string): number {
  const number = asNumber(value);
  if (number === undefined) throw new Error(`${name} is required`);
  return number;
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

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function stringRecord(value: Record<string, unknown>): Record<string, string> {
  return Object.fromEntries(Object.entries(value).filter(([, entry]) => typeof entry === "string")) as Record<string, string>;
}

