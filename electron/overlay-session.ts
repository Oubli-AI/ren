import { session, type Session } from 'electron'

export const OVERLAY_PARTITION = 'ron-overlays'

/** Origin string that preserves non-special custom schemes (Node returns `'null'` for `new URL('ron-app://shell').origin`). */
export function originOf(url: URL): string {
  return url.origin !== 'null' ? url.origin : `${url.protocol}//${url.host}`
}

export function getOverlaySession(): Session {
  const s = session.fromPartition(OVERLAY_PARTITION, { cache: false })
  s.setPermissionRequestHandler((_wc, _permission, callback) => callback(false))
  s.setPermissionCheckHandler(() => false)
  return s
}
