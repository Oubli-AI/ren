import { defineConfig, externalizeDepsPlugin } from 'electron-vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';
export default defineConfig({
    main: {
        plugins: [externalizeDepsPlugin()],
        build: {
            outDir: 'dist/electron',
            rollupOptions: {
                external: ['electron', 'electron-playwright-mcp'],
                input: {
                    index: resolve(__dirname, 'electron/main.ts'),
                    'renderer-server': resolve(__dirname, 'electron/renderer-server.ts'),
                    'agent-worker': resolve(__dirname, 'electron/agent-worker.ts')
                }
            }
        }
    },
    preload: {
        plugins: [externalizeDepsPlugin()],
        build: {
            outDir: 'dist/electron',
            emptyOutDir: false,
            rollupOptions: {
                input: {
                    preload: resolve(__dirname, 'electron/preload.ts'),
                    'repair-surface-preload': resolve(__dirname, 'electron/repair-surface-preload.ts'),
                    'context-surface-preload': resolve(__dirname, 'electron/context-surface-preload.ts'),
                    'screen-access-preload': resolve(__dirname, 'electron/screen-access-preload.ts'),
                    'quick-agent-preload': resolve(__dirname, 'electron/quick-agent-preload.ts')
                }
            }
        }
    },
    renderer: {
        root: '.',
        plugins: [react()],
        resolve: {
            alias: {
                '@': resolve(__dirname, './src'),
                '@catalyst': resolve(__dirname, './src/components/catalyst')
            }
        },
        build: {
            outDir: 'dist/renderer',
            rollupOptions: {
                input: {
                    index: resolve(__dirname, 'index.html'),
                    'repair-surface': resolve(__dirname, 'repair-surface.html'),
                    'context-surface': resolve(__dirname, 'context-surface.html'),
                    'quick-agent': resolve(__dirname, 'quick-agent.html')
                },
                output: {
                    manualChunks(id) {
                        if (id.includes('node_modules/@supabase/')) return 'vendor-supabase';
                        if (id.includes('node_modules/tslib/') || id.includes('node_modules/react-dom/') || id.includes('node_modules/react/')) return 'vendor-react';
                    }
                }
            }
        }
    }
});
