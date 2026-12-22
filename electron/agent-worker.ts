import { createHash } from 'node:crypto'

const lastHashes = new Map<string, string>()

type WorkerMessage =
  | { kind: 'dedupe'; id: number; key: string; jpeg: Uint8Array }
  | { kind: 'reset'; key: string }

process.parentPort.on('message', (event) => {
  const msg = event.data as WorkerMessage | null
  if (!msg || typeof msg !== 'object') return
  if (msg.kind === 'reset') {
    lastHashes.delete(msg.key)
    return
  }
  if (msg.kind !== 'dedupe') return
  const buf = Buffer.from(msg.jpeg)
  const hash = createHash('sha256').update(buf).digest('base64url')
  const changed = lastHashes.get(msg.key) !== hash
  if (changed) lastHashes.set(msg.key, hash)
  process.parentPort.postMessage({
    id: msg.id,
    changed,
    hash,
    base64: changed ? buf.toString('base64') : undefined,
  })
})
