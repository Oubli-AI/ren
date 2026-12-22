import { createReadStream } from 'node:fs'
import { stat } from 'node:fs/promises'
import { createServer } from 'node:http'
import { extname, join, normalize, sep } from 'node:path'

const [rootArg = '', portArg = '5173'] = process.argv.slice(2)
const root = normalize(rootArg)

const RENDERER_TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.css': 'text/css',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.wasm': 'application/wasm',
  '.mp3': 'audio/mpeg',
  '.mp4': 'video/mp4',
  '.webm': 'video/webm',
  '.txt': 'text/plain; charset=utf-8',
}

const server = createServer(async (request, response) => {
  const port = (server.address() as { port: number } | null)?.port
  const host = request.headers.host ?? ''
  if (host !== `localhost:${port}` && host !== `127.0.0.1:${port}`) {
    response.writeHead(403).end()
    return
  }
  let pathname: string
  try {
    pathname = decodeURIComponent(new URL(request.url ?? '/', `http://${host}`).pathname)
  } catch {
    response.writeHead(400).end()
    return
  }
  if (pathname === '/__migrate') {
    response.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      'X-Frame-Options': 'DENY',
    })
    response.end('<!doctype html><meta charset="utf-8">')
    return
  }
  const file = normalize(join(root, pathname === '/' ? 'index.html' : pathname))
  const info = extname(file) !== '.map' && file.startsWith(root + sep)
    ? await stat(file).catch(() => null)
    : null
  if (!info?.isFile()) {
    response.writeHead(404).end()
    return
  }
  const ext = extname(file)
  const headers: Record<string, string | number> = {
    'Content-Type': RENDERER_TYPES[ext] ?? 'application/octet-stream',
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Content-Length': info.size,
    'Cache-Control': ext === '.html'
      ? 'no-store'
      : pathname.startsWith('/assets/')
        ? 'public, max-age=31536000, immutable'
        : 'public, max-age=3600',
  }
  if (ext === '.html') headers['X-Frame-Options'] = 'DENY'
  response.writeHead(200, headers)
  createReadStream(file).pipe(response)
})

const listen = (port: number): Promise<string> => new Promise((resolve, reject) => {
  const onError = (error: NodeJS.ErrnoException) => {
    server.removeListener('listening', onListening)
    reject(error)
  }
  const onListening = () => {
    server.removeListener('error', onError)
    const address = server.address()
    if (!address || typeof address === 'string') {
      reject(new Error('Renderer server bound without a TCP port'))
      return
    }
    resolve(`http://localhost:${address.port}`)
  }
  server.once('error', onError)
  server.once('listening', onListening)
  server.listen(port, 'localhost')
})

process.parentPort.on('message', (event) => {
  if (event.data === 'close') server.close(() => process.exit(0))
})
process.once('SIGTERM', () => server.close(() => process.exit(0)))

void listen(Number(portArg) || 5173)
  .catch((error: NodeJS.ErrnoException) => (error?.code === 'EADDRINUSE' ? listen(0) : Promise.reject(error)))
  .then((url) => process.parentPort.postMessage(url))
  .catch((error) => {
    console.error('renderer-server failed:', error)
    process.exit(1)
  })
