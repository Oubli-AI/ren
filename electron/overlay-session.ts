import { session, type Session } from 'electron'

export const OVERLAY_PARTITION = 'ron-overlays'

export function getOverlaySession(): Session {
  const s = session.fromPartition(OVERLAY_PARTITION, { cache: false })
  s.setPermissionRequestHandler((_wc, _permission, callback) => callback(false))
  s.setPermissionCheckHandler(() => false)
  return s
}
