import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('electron', {
  quickAgent: {
    send: (request: unknown): Promise<void> => ipcRenderer.invoke('quick-agent:send', request),
    hide: () => ipcRenderer.send('quick-agent:hide'),
    onShown: (callback: () => void) => {
      const handler = () => callback()
      ipcRenderer.on('quick-agent:shown', handler)
      return () => ipcRenderer.removeListener('quick-agent:shown', handler)
    },
  },
})
