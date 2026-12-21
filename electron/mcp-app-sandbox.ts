/**
 * Dedicated two-origin HTTP sandbox server for MCP Apps (`@modelcontextprotocol/ext-apps`).
 *
 * Per the MCP Apps specification, untrusted view HTML MUST render inside an outer
 * sandbox proxy iframe served from a distinct origin that hosts NOTHING else
 * (404 for every path except `/sandbox.html`), with tamper-proof HTTP
 * `Content-Security-Policy` headers derived from `?csp=<json>`.
 */

import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http'

export interface McpAppResourceCsp {
  connectDomains?: string[] | undefined
  resourceDomains?: string[] | undefined
  frameDomains?: string[] | undefined
  baseUriDomains?: string[] | undefined
}

const DEFAULT_SANDBOX_PORT = 8935
const ALLOWED_REFERRER_RE = '^http://(localhost|127\\.0\\.0\\.1)(:|/|$)'

export function sanitizeCspDomains(domains: unknown): string[] {
  if (!Array.isArray(domains)) return []
  return domains.filter(
    (entry): entry is string =>
      typeof entry === 'string' && entry.length > 0 && !/[;\r\n'"\s]/.test(entry),
  )
}

export function buildMcpAppCspHeader(csp?: McpAppResourceCsp): string {
  const resourceDomains = sanitizeCspDomains(csp?.resourceDomains).join(' ')
  const connectDomains = sanitizeCspDomains(csp?.connectDomains).join(' ')
  const frameDomains = sanitizeCspDomains(csp?.frameDomains).join(' ') || null
  const baseUriDomains = sanitizeCspDomains(csp?.baseUriDomains).join(' ') || null

  const directives = [
    "default-src 'self' 'unsafe-inline'",
    `script-src 'self' 'unsafe-inline' 'unsafe-eval' blob: data: ${resourceDomains}`.trim(),
    `style-src 'self' 'unsafe-inline' blob: data: ${resourceDomains}`.trim(),
    `img-src 'self' data: blob: ${resourceDomains}`.trim(),
    `font-src 'self' data: blob: ${resourceDomains}`.trim(),
    `media-src 'self' data: blob: ${resourceDomains}`.trim(),
    `connect-src 'self' ${connectDomains}`.trim(),
    `worker-src 'self' blob: ${resourceDomains}`.trim(),
    frameDomains ? `frame-src ${frameDomains}` : "frame-src 'none'",
    "object-src 'none'",
    baseUriDomains ? `base-uri ${baseUriDomains}` : "base-uri 'none'",
  ]

  return directives.join('; ')
}

function buildSandboxHtml(allowFileHost: boolean): string {
  // Double-iframe relay matching @modelcontextprotocol/ext-apps basic-host sandbox.ts.
  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>MCP App Sandbox</title>
  <style>
    html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: transparent; }
    iframe { width: 100%; height: 100%; border: none; display: block; }
  </style>
</head>
<body>
<script>
(function () {
  var ALLOW_FILE_HOST = ${allowFileHost ? 'true' : 'false'};
  var ALLOWED_REFERRER = new RegExp(${JSON.stringify(ALLOWED_REFERRER_RE)});
  var RESOURCE_READY = "ui/notifications/sandbox-resource-ready";
  var PROXY_READY = "ui/notifications/sandbox-proxy-ready";

  if (window.self === window.top) {
    throw new Error("MCP App sandbox may only load inside an iframe.");
  }

  var expectedHostOrigin = "";
  var postTargetOrigin = "*";
  if (document.referrer) {
    if (!ALLOWED_REFERRER.test(document.referrer)) {
      throw new Error("Embedding origin not allowed: " + document.referrer);
    }
    expectedHostOrigin = new URL(document.referrer).origin;
    postTargetOrigin = expectedHostOrigin;
  } else if (!ALLOW_FILE_HOST) {
    throw new Error("Missing referrer for MCP App sandbox.");
  }

  var ownOrigin = new URL(window.location.href).origin;

  // Isolation self-test: accessing window.top must throw SecurityError across origins.
  try {
    window.top.alert("Sandbox isolation broken");
    throw "FAIL";
  } catch (err) {
    if (err === "FAIL") {
      throw new Error("Sandbox isolation self-test failed.");
    }
  }

  var inner = document.createElement("iframe");
  inner.setAttribute("sandbox", "allow-scripts allow-same-origin allow-forms");
  document.body.appendChild(inner);

  function buildAllowAttr(permissions) {
    if (!permissions || typeof permissions !== "object") return "";
    var list = [];
    if (permissions.camera) list.push("camera");
    if (permissions.microphone) list.push("microphone");
    if (permissions.geolocation) list.push("geolocation");
    if (permissions.clipboardWrite) list.push("clipboard-write");
    return list.join("; ");
  }

  window.addEventListener("message", function (event) {
    if (event.source === window.parent) {
      if (expectedHostOrigin && event.origin !== expectedHostOrigin) {
        return;
      }
      var data = event.data;
      if (data && data.method === RESOURCE_READY && data.params) {
        var params = data.params;
        if (typeof params.sandbox === "string") {
          inner.setAttribute("sandbox", params.sandbox);
        }
        var allowAttr = buildAllowAttr(params.permissions);
        if (allowAttr) {
          inner.setAttribute("allow", allowAttr);
        }
        if (typeof params.html === "string") {
          var doc = inner.contentDocument || (inner.contentWindow && inner.contentWindow.document);
          if (doc) {
            doc.open();
            doc.write(params.html);
            doc.close();
          } else {
            inner.srcdoc = params.html;
          }
        }
      } else if (inner && inner.contentWindow) {
        inner.contentWindow.postMessage(data, "*");
      }
    } else if (event.source === inner.contentWindow) {
      if (event.origin !== ownOrigin) {
        return;
      }
      window.parent.postMessage(event.data, postTargetOrigin);
    }
  });

  window.parent.postMessage({ jsonrpc: "2.0", method: PROXY_READY, params: {} }, postTargetOrigin);
})();
</script>
</body>
</html>`
}

export interface McpAppSandboxServerHandle {
  origin: string
  port: number
  close: () => Promise<void>
}

function handleRequest(
  req: IncomingMessage,
  res: ServerResponse,
  sandboxHtml: string,
): void {
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.writeHead(405, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Method Not Allowed')
    return
  }
  const parsed = new URL(req.url ?? '/', 'http://127.0.0.1')
  if (parsed.pathname !== '/sandbox.html') {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Not Found')
    return
  }

  let csp: McpAppResourceCsp | undefined
  const rawCsp = parsed.searchParams.get('csp')
  if (rawCsp) {
    try {
      const candidate: unknown = JSON.parse(rawCsp)
      if (candidate && typeof candidate === 'object') {
        csp = candidate as McpAppResourceCsp
      }
    } catch {
      // Malformed CSP param falls back to strictest default policy.
    }
  }

  res.writeHead(200, {
    'Content-Type': 'text/html; charset=utf-8',
    'Content-Security-Policy': buildMcpAppCspHeader(csp),
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  })
  if (req.method === 'HEAD') {
    res.end()
    return
  }
  res.end(sandboxHtml)
}

function listenOnPort(server: Server, port: number): Promise<number> {
  return new Promise((resolve, reject) => {
    const onError = (err: NodeJS.ErrnoException) => {
      server.removeListener('listening', onListening)
      reject(err)
    }
    const onListening = () => {
      server.removeListener('error', onError)
      const addr = server.address()
      if (!addr || typeof addr === 'string') {
        reject(new Error('MCP App sandbox server bound without a TCP port'))
        return
      }
      resolve(addr.port)
    }
    server.once('error', onError)
    server.once('listening', onListening)
    server.listen(port, '127.0.0.1')
  })
}

export async function startMcpAppSandboxServer(options?: {
  port?: number | undefined
  allowFileHost?: boolean | undefined
}): Promise<McpAppSandboxServerHandle> {
  const configuredPort =
    options?.port ?? (Number(process.env['RON_MCP_APP_SANDBOX_PORT']) || DEFAULT_SANDBOX_PORT)
  const allowFileHost = options?.allowFileHost ?? !process.env['ELECTRON_RENDERER_URL']
  const sandboxHtml = buildSandboxHtml(allowFileHost)
  const server = createServer((req, res) => handleRequest(req, res, sandboxHtml))

  let boundPort: number
  try {
    boundPort = await listenOnPort(server, configuredPort)
  } catch (err) {
    const code = (err as NodeJS.ErrnoException | null)?.code
    if (code === 'EADDRINUSE' && configuredPort !== 0) {
      boundPort = await listenOnPort(server, 0)
    } else {
      throw err
    }
  }

  return {
    origin: `http://127.0.0.1:${boundPort}`,
    port: boundPort,
    close: () => new Promise<void>((resolve) => server.close(() => resolve())),
  }
}
