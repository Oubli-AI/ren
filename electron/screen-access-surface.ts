/**
 * Screen access helper: a small window that floats beside System Settings while macOS keeps Oubli from recording the
 * screen. It shows Oubli's own app icon, which the user drags into Privacy & Security › Screen & System Audio
 * Recording (a native file drag carrying Oubli's app bundle, `webContents.startDrag`), so Oubli never has to be found in
 * the Add panel. It closes itself once macOS no longer denies Oubli, or from its close button.
 */
import { app, BrowserWindow, ipcMain, nativeImage, powerMonitor, screen, systemPreferences, type NativeImage } from 'electron'
import { resolve } from 'node:path'
import { getOverlaySession } from './overlay-session'

const WIDTH = 340
const HEIGHT = 196
const MARGIN = 24

const HTML = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline';" />
<style>
  :root { --bg: #FAF9F7; --fg: #111114; --muted: #76736E; --line: #DCD8D0; --volt: #F05206; --tint: rgba(240, 82, 6, 0.08); }
  @media (prefers-color-scheme: dark) {
    :root { --bg: #16181E; --fg: #F5F3EF; --muted: #81807C; --line: #232630; --volt: #FF832B; --tint: rgba(255, 107, 26, 0.12); }
  }
  html, body { margin: 0; height: 100%; background: transparent; overflow: hidden; user-select: none; -webkit-user-select: none;
    font-family: "Switzer", -apple-system, BlinkMacSystemFont, system-ui, sans-serif; -webkit-font-smoothing: antialiased; }
  .card { position: absolute; inset: 8px; box-sizing: border-box; display: flex; gap: 16px; align-items: center; padding: 18px 20px;
    border-radius: 12px; background: var(--bg); color: var(--fg); border: 1px solid var(--line);
    box-shadow: 0 12px 32px rgba(11, 12, 23, 0.18); -webkit-app-region: drag; }
  .grab { -webkit-app-region: no-drag; flex: none; width: 88px; height: 88px; border-radius: 12px; display: grid; place-items: center;
    background: var(--tint); outline: 1.5px dashed var(--volt); outline-offset: -1.5px; cursor: grab; }
  .grab:active { cursor: grabbing; }
  .grab img { width: 64px; height: 64px; pointer-events: none; }
  h1 { margin: 0 0 6px; font-size: 17px; line-height: 1.2; font-weight: 700; letter-spacing: -0.01em; }
  p { margin: 0; font-size: 13px; line-height: 1.45; color: var(--muted); }
  b { color: var(--fg); font-weight: 600; }
  .close { -webkit-app-region: no-drag; position: absolute; top: 8px; right: 8px; width: 24px; height: 24px; border: 0; border-radius: 999px;
    background: transparent; color: var(--muted); font-size: 16px; line-height: 24px; cursor: pointer; }
  .close:hover { background: var(--tint); color: var(--fg); }
</style>
</head>
<body>
  <div class="card">
    <div class="grab" id="grab" draggable="true" title="Drag Oubli into the list"><img src="{{icon}}" alt="Oubli" /></div>
    <div>
      <h1>Let Oubli see your screen</h1>
      <p><b>Drag Oubli</b> into the list in System Settings and turn it on. Reopen Oubli when macOS asks.</p>
    </div>
    <button class="close" id="close" aria-label="Close">×</button>
  </div>
  <script>
    document.getElementById('grab').addEventListener('dragstart', (event) => { event.preventDefault(); window.screenAccess.drag() })
    document.getElementById('close').addEventListener('click', () => window.screenAccess.close())
  </script>
</body>
</html>`

/** The `.app` bundle macOS lists in Privacy & Security: Oubli.app, or Electron.app when run from source. */
function appBundle(): string | null {
  const bundle = resolve(app.getPath('exe'), '..', '..', '..')
  return bundle.endsWith('.app') ? bundle : null
}

export class ScreenAccessSurface {
  /** True while the helper's window is being made, so main's stray-window adoption leaves it alone. */
  static creating = false
  private win: BrowserWindow | null = null
  private watch: NodeJS.Timeout | null = null
  private icon: NativeImage | null = null
  private iconDataUrl: string | null = null

  constructor(
    private readonly preload: string,
    /** Oubli's own icon, shown and dragged in place of the bundle's (Electron's when run from source). */
    private readonly renIcon: () => string | undefined,
  ) {
    ipcMain.on('screen-access:drag', (event) => {
      const bundle = appBundle()
      if (!this.win || this.win.isDestroyed() || event.senderFrame !== this.win.webContents.mainFrame || !bundle || !this.icon) return
      event.sender.startDrag({ file: bundle, icon: this.icon.resize({ width: 64, height: 64 }) })
    })
    ipcMain.on('screen-access:close', (event) => {
      if (this.win && !this.win.isDestroyed() && event.senderFrame === this.win.webContents.mainFrame) this.close()
    })
  }

  async show(): Promise<void> {
    const bundle = appBundle()
    if (process.platform !== 'darwin' || !bundle) return
    if (this.win && !this.win.isDestroyed()) {
      this.win.showInactive()
      this.win.moveTop()
      return
    }
    const renIcon = this.renIcon()
    this.icon ??= renIcon ? nativeImage.createFromPath(renIcon) : await nativeImage.createThumbnailFromPath(bundle, { width: 128, height: 128 })
    const area = screen.getDisplayNearestPoint(screen.getCursorScreenPoint()).workArea
    const surfaceSession = getOverlaySession()
    ScreenAccessSurface.creating = true
    let win: BrowserWindow
    try {
      win = new BrowserWindow({
        width: WIDTH,
        height: HEIGHT,
        x: area.x + area.width - WIDTH - MARGIN,
        y: area.y + MARGIN,
        frame: false,
        transparent: true,
        hasShadow: false,
        resizable: false,
        minimizable: false,
        maximizable: false,
        fullscreenable: false,
        skipTaskbar: true,
        alwaysOnTop: true,
        acceptFirstMouse: true,
        show: false,
        webPreferences: {
          session: surfaceSession,
          preload: this.preload,
          sandbox: true,
          contextIsolation: true,
          nodeIntegration: false,
          webSecurity: true,
          spellcheck: false,
        },
      })
    } finally {
      ScreenAccessSurface.creating = false
    }
    win.setAlwaysOnTop(true, 'floating')
    win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true })
    win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }))
    win.webContents.on('will-navigate', (event) => event.preventDefault())
    win.once('ready-to-show', () => win.showInactive())
    win.on('closed', () => {
      if (this.win === win) this.win = null
      if (this.watch) clearInterval(this.watch)
      this.watch = null
      this.icon = null
      this.iconDataUrl = null
    })
    this.win = win
    // Once Privacy & Security lets Oubli record, the helper has done its job (macOS then offers Quit & Reopen).
    this.watch = setInterval(() => {
      if (powerMonitor.getSystemIdleState(60) === 'locked') return
      if (systemPreferences.getMediaAccessStatus('screen') !== 'denied') this.close()
    }, 1000)
    this.iconDataUrl ??= this.icon.resize({ width: 128, height: 128 }).toDataURL()
    await win.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(HTML.replace('{{icon}}', this.iconDataUrl))}`)
  }

  close(): void {
    if (this.win && !this.win.isDestroyed()) this.win.close()
  }
}
