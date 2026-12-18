// Ren.app: `npm run app` builds it into release/. Its Info.plist declares http, https and HTML files
// (CFBundleURLTypes, CFBundleDocumentTypes), which is what macOS reads to list a web browser, and Electron can make an
// app the default only for the schemes its bundle declares (app.setAsDefaultProtocolClient). Ren itself runs on the
// server the checkout's .env names (VITE_API_BASE_URL); the app runs only ren desktop's link to Ren's hub from this
// checkout (`renRepo`, read by electron/main.ts), so build it where the checkout's venv is.
const { execFileSync } = require('node:child_process')
const { existsSync } = require('node:fs')
const { dirname, join, resolve } = require('node:path')

function resolveRenRepo() {
  if (process.env.REN_REPO) return resolve(process.env.REN_REPO)
  if (existsSync(join(__dirname, 'venv', 'bin', 'python'))) return __dirname
  try {
    const commonDir = execFileSync('git', ['rev-parse', '--git-common-dir'], { cwd: __dirname, encoding: 'utf8' }).trim()
    const mainCheckout = dirname(resolve(__dirname, commonDir))
    if (existsSync(join(mainCheckout, 'venv', 'bin', 'python'))) return mainCheckout
  } catch {
    // Fall back to __dirname if git is unavailable.
  }
  return __dirname
}

module.exports = {
  appId: 'com.oubliai.ren',
  productName: 'Ren',
  directories: { output: 'release' },
  files: ['dist/electron/**', 'dist/renderer/**', 'public/ren-app-icon.png'],
  asar: false,
  npmRebuild: false,
  extraMetadata: { renRepo: resolveRenRepo() },
  protocols: [{ name: 'Web site URL', schemes: ['http', 'https'], role: 'Viewer' }],
  fileAssociations: [{ ext: ['html', 'htm', 'xhtml'], name: 'HTML document', role: 'Viewer' }],
  mac: {
    target: 'dir',
    icon: 'public/ren-app-icon.png',
    category: 'public.app-category.productivity',
    identity: '-',
    hardenedRuntime: false,
    extendInfo: {
      NSMicrophoneUsageDescription: 'Ren listens when you talk to it.',
      NSCameraUsageDescription: 'Ren sees your camera when you share it.',
    },
  },
}
