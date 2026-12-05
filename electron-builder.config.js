// Ren.app: `npm run app` builds it into release/. Its Info.plist declares http, https and HTML files
// (CFBundleURLTypes, CFBundleDocumentTypes), which is what macOS reads to list a web browser, and Electron can make an
// app the default only for the schemes its bundle declares (app.setAsDefaultProtocolClient). The app runs ren's backend
// from this checkout (`renRepo`, read by electron/main.ts), so build it where the backend's venv is.
module.exports = {
  appId: 'com.oubliai.ren',
  productName: 'Ren',
  directories: { output: 'release' },
  files: ['dist/electron/**', 'dist/renderer/**', 'public/ren-app-icon.png'],
  asar: false,
  npmRebuild: false,
  extraMetadata: { renRepo: __dirname },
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
