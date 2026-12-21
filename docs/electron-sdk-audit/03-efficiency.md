# Electron 39.8.10 Efficiency Audit — CPU, Battery, and Idle Resources

**Scope:** Main-process, `WebContentsView`, session, power, network, Chromium switch, and headless VPS (`IS_CLOUD_BROWSER`) efficiency across `electron/`. Read-only audit; zero source files modified.  
**Target SDK:** Electron **39.8.10** (Chromium **142**).  
**Primary Sources:**
- Type definitions: `/Users/tims-stuff/.gemini/antigravity/worktrees/ren-v5/node_modules/electron/electron.d.ts` (all line citations below refer to this file)
- Official docs: `https://www.electronjs.org/docs/latest/api/*` (canonical URLs verified from `electron.d.ts` and `electronjs.org`)
- Codebase: `/Users/tims-stuff/.gemini/antigravity/worktrees/RonBrowserRebuild/ren-vps-native-fixes/electron/` and `deploy/systemd/ron-browser.service`

---

## Current Baseline (Already Implemented — Do Not Duplicate)

| Area | Status in Ren | Evidence |
|---|---|---|
| Headless GPU disabling | Already disables hardware acceleration and appends `disable-gpu`, `disable-gpu-compositing`, `disable-software-rasterizer` when `IS_CLOUD_BROWSER` or `ELECTRON_DISABLE_GPU === '1'`. | `electron/main.ts:50-57` |
| Cloud browser shell URL | Loads `about:blank` into `mainWindow` when `IS_CLOUD_BROWSER` is true (avoids loading React chrome on VPS). | `electron/main.ts:1476-1477` |
| Cloud global shortcut skip | Skips `globalShortcut.register(QUICK_AGENT_SHORTCUT, ...)` when `IS_CLOUD_BROWSER` is true. | `electron/main.ts:1870` |
| Detached tab throttling | Calls `existing.view.webContents.setBackgroundThrottling(true)` when detaching non-displayed tab views in `syncVisibleViews`. | `electron/main.ts:518-520` |
| Internal-page view teardown | Closes and discards hidden `WebContentsView` when a tab navigates to `ron://` or `about:blank`. | `electron/main.ts:749-752` |
| Main shell & `quickAgentWindow` throttling | Both omit `backgroundThrottling`, inheriting Electron's default `true`. | `electron/main.ts:1257-1264`, `1530-1535` |
| `powerSaveBlocker` type discipline | Uses `'prevent-app-suspension'` (allows screen-off) only while `voiceConversations.size > 0`, ref-counted per `sender.id`, cleaned up on `destroyed`, `render-process-gone`, and `before-quit`. | `electron/main.ts:1986-2030` |
| Persistent V8 code cache | Configures `tabSession.setCodeCachePath(join(app.getPath('userData'), 'code-cache'))`. | `electron/main.ts:1401-1403` |
| Hidden-safe page capture | `browser:screenshot` passes `{ stayHidden: true }` to `capturePage`. | `electron/main.ts:2430` |
| `browser:get-panel-context` batching | Combines selection, `innerText`, and `outerHTML` reads into one `executeJavaScript` IIFE. | `electron/main.ts:2352-2356` |
| Anti-throttling switches absent | Neither `disable-background-timer-throttling` nor `disable-renderer-backgrounding` is appended anywhere in `electron/`. | Verified across `electron/*.ts` |
| `ScreenAccessSurface` teardown | Clears its 1s `setInterval` on window `closed`. | `electron/screen-access-surface.ts:136-140` |
| `TabsManager.reset()` cleanup | Closes all tab `WebContents` and clears `programmaticFocusTimer` on `mainWindow` close. | `electron/main.ts:958-974`, `1450` |
| `desktopLink` / `mcpAppSandbox` shutdown | Kills `desktopLink` and closes `mcpAppSandbox` and `oauthServer` on `will-quit`. | `electron/main.ts:1764-1773`, `1875-1881` |

---

## Executive Summary Table

Ordered by Priority (`P0`, `P1`, `P2`), then Impact/LOC ratio.

| # | Priority | Feature | Native Electron 39 API | Target File(s) | Exact LOC | Expected Impact |
|---|---|---|---|---|---|---|
| 1 | P0 | Restore `backgroundThrottling: true` on all 3 overlay surfaces (stops whole-window frame pumping) | `WebPreferences.backgroundThrottling` (`:18381`) | `context-surface.ts`, `repair-surface.ts`, `split-drop-surface.ts` | `+0 / -0 / 3 mod` (net `0`) | **Critical:** Eliminates continuous compositor frame drawing/swapping across `mainWindow` and every tab while minimized, hidden, or occluded |
| 2 | P0 | Default external tabs to `backgroundThrottling: true`; drop unattached `materializeView` unthrottle | `WebPreferences.backgroundThrottling` (`:18381`), `setBackgroundThrottling` (`:17653`) | `electron/main.ts` | `+0 / -6 / 1 mod` (net `-6`) | **High:** Allows Chromium to throttle minimized/occluded/unattached tabs (saves idle renderer CPU, GPU, and battery) |
| 3 | P0 | Fix `powerSaveBlocker` reload leak (`did-navigate`) and add `isStarted()` guard | `powerSaveBlocker.isStarted` (`:10748`), `stop` (`:10770`), `did-navigate` (`:15991`) | `electron/main.ts` | `+2 / -0 / 2 mod` (net `+2`) | **High:** Eliminates indefinite sleep prevention if shell reloads mid-voice-call |
| 4 | P0 | Narrow `webRequest` filters to `types: ['subFrame']` and skip on `IS_CLOUD_BROWSER` | `WebRequestFilter.types` (`:18725`), `onBeforeSendHeaders` (`:18644`), `onHeadersReceived` (`:18677`) | `electron/main.ts` | `+2 / -0 / 2 mod` (net `+2`) | **High:** Removes main-process IPC hop and JS callback on every shell XHR/SSE/font/image/script/WebSocket request |
| 5 | P0 | Headless VPS hardening: `mute-audio`, `disable-background-networking`, spellcheck off, skip `mcpAppSandbox` | `app.commandLine.appendSwitch` (`:6958`), `session.setSpellCheckerEnabled` (`:12888`) | `electron/main.ts` | `+8 / -0 / 1 mod` (net `+8`) | **High (VPS):** Drops audio mixer/sink overhead, background Google/Chromium pings, Hunspell init, and unused `:8935` HTTP server |
| 6 | P1 | Restrict `autoplayPolicy` on external tabs to `'document-user-activation-required'` | `WebPreferences.autoplayPolicy` (`:18373`) | `electron/main.ts` | `+1 / -0 / 0 mod` (net `+1`) | **High:** Stops unprompted video/audio decode and GPU/battery drain in new or restored tabs (matches Chrome) |
| 7 | P1 | Wire `powerMonitor` lifecycle (`suspend`/`resume`, `lock-screen`/`unlock-screen`, `on-battery`/`on-ac`) | `powerMonitor` (`:10469-10738`) | `electron/main.ts` | `+19 / -0 / 1 mod` (net `+19`) | **Med-High:** Halts new image animations on lock/suspend (`noAnimation`) and caps to `animateOnce` on battery |
| 8 | P1 | React to thermal & CPU speed-limit throttling with hysteresis | `thermal-state-change` (`:10620`), `getCurrentThermalState` (`:10711`), `speed-limit-change` (`:10579`), `setImageAnimationPolicy` (`:17697`) | `electron/main.ts` | `+13 / -0 / 1 mod` (net `+13`) | **Med-High:** Sheds animated image decoding load when macOS/Windows enters `serious`/`critical` or `<75%` CPU limit |
| 9 | P1 | Gate `desktopLink` restarts with `net.isOnline()`, exponential backoff (`2s→60s`), and suspend pause | `net.isOnline` (`:10003`), `powerMonitor` (`:10542`, `:10599`) | `electron/main.ts` | `+16 / -3 / 2 mod` (net `+13`) | **Med-High:** Stops 30×/min Python subprocess spawn storms while offline, asleep, or misconfigured |
| 10 | P1 | Smart background-tab muting (mute idle detached tabs without killing active music) | `isCurrentlyAudible` (`:17432`), `setAudioMuted` (`:17648`), `audio-state-changed` (`:15261`) | `electron/main.ts` | `+15 / -0 / 0 mod` (net `+15`) | **Medium:** Blocks delayed background ad/autoplay audio from waking audio threads; mutes all cloud tabs |
| 11 | P1 | Flush DOMStorage on quit/suspend, close `serveRenderer()` HTTP server, merge duplicate `will-quit` | `session.flushStorageData` (`:12574`) | `electron/main.ts` | `+10 / -2 / 0 mod` (net `+8`) | **Medium:** Prevents DOMStorage loss/dirty LevelDB recovery on restart and closes leaked loopback server |
| 12 | P2 | Batch `tabs:get-context` 3 sequential `executeJavaScript` calls into 1 | `webContents.executeJavaScript` | `electron/main.ts` | `+0 / -1 / 11 mod` (net `-1`) | **Low-Med:** Cuts 2 IPC round-trips and renderer wakeups per tab context extraction |
| 13 | P2 | Disable spellchecker on display-only overlay sessions | `session.setSpellCheckerEnabled` (`:12888`) | `repair-surface.ts`, `split-drop-surface.ts` | `+2 / -0 / 0 mod` (net `+2`) | **Low:** Avoids Hunspell init/overhead on zero-input surfaces (Windows/Linux) |
| 14 | P2 | Skip `ScreenAccessSurface` 1s `setInterval` poll when screen is locked | `powerMonitor.getSystemIdleState` (`:10719`) | `electron/screen-access-surface.ts` | `+1 / -0 / 1 mod` (net `+1`) | **Low:** Avoids wasted TCC/IPC polls every second while Mac is locked |
| 15 | P2 | Add 3-minute `.unref()` idle timeout to abandoned `oauthServer` listener | Node `http.Server.close()` / `Timeout.unref()` | `electron/main.ts` | `+6 / -0 / 0 mod` (net `+6`) | **Low:** Releases lingering loopback socket when OAuth tab is closed mid-flow |

*(Note: Item 9 shares the `electron/main.ts:1` import edit with Item 7, so line 1 is counted once.)*

---

## Detailed Recommendations

### 1. Restore `backgroundThrottling: true` on All Three Overlay Surfaces — `P0`

- **Native API & Docs Reference:** `WebPreferences.backgroundThrottling?: boolean` (`electron.d.ts:18375-18381`); `https://www.electronjs.org/docs/latest/api/structures/web-preferences`.
  > Verbatim from `electron.d.ts:18376-18378`: *"When at least one webContents displayed in a single browserWindow has disabled `backgroundThrottling` then frames will be drawn and swapped for the whole window and other webContents displayed by it. Defaults to `true`."*
- **Current Gap in Ren:**
  - `electron/context-surface.ts:387` (`widgetView` is permanently mounted on `mainWindow.contentView` — single-handedly defeats throttling for the **entire window and every tab inside it**)
  - `electron/repair-surface.ts:167` (keeps `backgroundThrottling: false` both when mounted and when detached in `detach()`, line 211)
  - `electron/split-drop-surface.ts:399` (keeps `backgroundThrottling: false` both during drag and while parked detached in `detach()`, line 439)
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/context-surface.ts:387
          backgroundThrottling: true,
  // electron/repair-surface.ts:167
          backgroundThrottling: true,
  // electron/split-drop-surface.ts:399
            backgroundThrottling: true,
  ```
- **Exact LOC Required:** `+0 / -0 / 3 mod` (net `0`). One property flipped per overlay constructor is the absolute minimum because Chromium requires every displayed `WebContents` in the window to allow throttling before window-wide frame swapping stops.
- **Impact & Tradeoffs / Caveats:** Highest ROI fix in the entire codebase. `backgroundThrottling: true` only throttles timers/animations when the view is backgrounded (hidden, minimized, occluded, or detached) — visible overlays continue painting at full refresh rate. Verify `ContextSurface` notice animations pause only when the window is actually minimized/occluded, not while visible.

---

### 2. Default External Tabs to `backgroundThrottling: true` and Stop Unthrottling Unattached Automation Views — `P0`

- **Native API & Docs Reference:** `WebPreferences.backgroundThrottling` (`electron.d.ts:18381`); `WebContents.setBackgroundThrottling(allowed: boolean): void` (`electron.d.ts:17653`); `https://www.electronjs.org/docs/latest/api/web-contents`.
- **Current Gap in Ren:**
  - `electron/main.ts:811`: `TabsManager.ensureView` creates every external tab with `backgroundThrottling: false`.
  - `electron/main.ts:537, 550, 573`: `syncVisibleViews` forces `setBackgroundThrottling(false)` on fullscreen, single, and split views — preventing Chromium from throttling them when `mainWindow` is minimized, hidden, or occluded.
  - `electron/main.ts:919-921`: `materializeView` calls `setBackgroundThrottling(false)` on an **unattached** background automation tab (never added to `contentView`).
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:811 (ensureView)
          backgroundThrottling: true
  // electron/main.ts:537, 550, 573 (syncVisibleViews) — delete these 3 lines:
  // - fsTab.view!.webContents.setBackgroundThrottling(false)
  // - tab.view!.webContents.setBackgroundThrottling(false)
  // - tab.view!.webContents.setBackgroundThrottling(false)
  // electron/main.ts:919-921 (materializeView) — delete these 3 lines:
  // - if (tab.view && !tab.view.webContents.isDestroyed()) {
  // -   tab.view.webContents.setBackgroundThrottling(false)
  // - }
  ```
- **Exact LOC Required:** `+0 / -6 / 1 mod` (net `-6`). Removing the 6 explicit override lines and flipping the constructor option to `true` delegates throttling directly to Chromium's native visibility/occlusion tracker with zero custom state.
- **Impact & Tradeoffs / Caveats:** Eliminates full-speed JS timer and `requestAnimationFrame` burn in minimized, occluded, and detached automation tabs. Safe for `electron-playwright-mcp`: its `/screenshot` handler already calls `requireVisibleActiveTab()` (`electron-playwright-mcp/src/electron/index.ts:356`) and refuses unattached views. `syncVisibleViews` line 519 (`setBackgroundThrottling(true)` on detach) is retained as an idempotent safeguard. On Windows (`CalculateNativeWinOcclusion`, enabled by default) and macOS (`MacWebContentsOcclusion`), fully occluded windows throttle automatically.

---

### 3. Fix `powerSaveBlocker` Reload Leak and Add `isStarted()` Guard — `P0`

- **Native API & Docs Reference:** `powerSaveBlocker.isStarted(id: number): boolean` (`electron.d.ts:10748`), `powerSaveBlocker.stop(id: number): boolean` (`electron.d.ts:10770`), `webContents.on('did-navigate', ...)` (`electron.d.ts:15991`); `https://www.electronjs.org/docs/latest/api/power-save-blocker`.
- **Current Gap in Ren:** `electron/main.ts:2010-2016` attaches `once('destroyed')` and `once('render-process-gone')` to release `voiceConversations`, but **not** `did-navigate`. A shell reload (`Cmd+R`, dev HMR full reload, or crash-recovery reload) tears down React without running `useVoiceAwake`'s cleanup (`src/lib/voice-awake.ts:8`) and without firing `destroyed` or `render-process-gone` — leaking `'prevent-app-suspension'` until app quit. Lines `1992` and `2027` also call `stop()` without checking `isStarted()`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:1992 (inside syncVoiceBlocker)
      if (powerSaveBlocker.isStarted(voiceBlocker)) powerSaveBlocker.stop(voiceBlocker)
  // electron/main.ts:2010-2016 (inside ipcMain.on('voice:awake'))
        sender.once('did-navigate', onRelease)
  // ...and inside the detach closure:
            sender.removeListener('did-navigate', onRelease)
  // electron/main.ts:2027 (inside app.on('before-quit'))
      if (powerSaveBlocker.isStarted(voiceBlocker)) powerSaveBlocker.stop(voiceBlocker)
  ```
- **Exact LOC Required:** `+2 / -0 / 2 mod` (net `+2`). Both `once('did-navigate')` and its paired `removeListener` are required so normal voice teardown doesn't accumulate stale listeners, and both `stop()` sites need `isStarted()` for defensive discipline.
- **Impact & Tradeoffs / Caveats:** Prevents laptops from staying awake overnight (battery drain to 0%) after a single shell reload during a voice session. Same-document hash routes (`#signin`, `#quick`) emit `did-navigate-in-page`, not `did-navigate`, so in-app view changes will not falsely drop the blocker. Active voice calls intentionally keep `'prevent-app-suspension'` across screen lock (`lock-screen`), matching `electron/main.ts:1984-1985`.

---

### 4. Narrow `webRequest` Filters to `types: ['subFrame']` and Skip on `IS_CLOUD_BROWSER` — `P0`

- **Native API & Docs Reference:** `WebRequestFilter.types` (`electron.d.ts:18725`), `webRequest.onBeforeSendHeaders` (`electron.d.ts:18644`), `webRequest.onHeadersReceived` (`electron.d.ts:18677`); `https://www.electronjs.org/docs/latest/api/structures/web-request-filter`.
- **Current Gap in Ren:** `electron/main.ts:1342-1392` attaches both `onBeforeSendHeaders` and `onHeadersReceived` to `win.webContents.session` (`defaultSession`) with `{ urls: ['*://*/*'] }` and **no `types` filter**. Every single shell request (API `fetch`, SSE streams, Supabase, scripts, stylesheets, fonts, images, WebSockets) hops into the main process JS callback even though both handlers only mutate `subFrame` traffic (YouTube `/embed/` iframes and Embed Tabs). Both hooks are also registered on `IS_CLOUD_BROWSER`, where `mainWindow` loads `about:blank`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:1342-1392
    if (!IS_CLOUD_BROWSER) {
      // line 1343:
      { urls: ['*://*/*'], types: ['subFrame'] },
      // line 1371:
      { urls: ['*://*/*'], types: ['subFrame'] },
    }
  ```
- **Exact LOC Required:** `+2 / -0 / 2 mod` (net `+2`). Adding `types: ['subFrame']` pushes filtering down to Chromium's C++ network service, and the `if (!IS_CLOUD_BROWSER)` wrapper skips registration entirely on the headless VPS.
- **Impact & Tradeoffs / Caveats:** Eliminates main-process CPU wakeups and event-loop latency on every non-iframe shell request (notably high-frequency API/media/font traffic and SSE connections). Caveat: `isYouTubeEmbed` in `onBeforeSendHeaders` (`main.ts:1345-1346`) matches embedded `<iframe>` URLs (`subFrame`); external YouTube tabs use `tabSession` (`persist:default`), not `defaultSession`, so they are unaffected.

---

### 5. Headless VPS Hardening: Switches, Spellcheck Off, and Skip Unused `mcpAppSandbox` — `P0`

- **Native API & Docs Reference:** `app.commandLine.appendSwitch(the_switch: string, value?: string): void` (`electron.d.ts:6958`), `session.setSpellCheckerEnabled(enable: boolean): void` (`electron.d.ts:12888`); `https://www.electronjs.org/docs/latest/api/command-line`, `https://www.electronjs.org/docs/latest/api/session`.
- **Current Gap in Ren:** Beyond `DISABLE_GPU` (`electron/main.ts:50-57`) and `about:blank` (`main.ts:1476-1477`), `IS_CLOUD_BROWSER` still:
  1. initializes Chromium's audio stack under Xvfb (`deploy/systemd/ron-browser.service:21`),
  2. runs background networking (Safe Browsing, metrics, CRLSets, component checks),
  3. leaves Hunspell spellchecker enabled on both `tabSession` and `defaultSession` (`main.ts:1396-1410`), and
  4. starts the unused `mcpAppSandbox` HTTP server on port `8935` (`main.ts:1866`).
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:58 (after DISABLE_GPU block; before app.whenReady)
  if (IS_CLOUD_BROWSER) {
    app.commandLine.appendSwitch('mute-audio')
    app.commandLine.appendSwitch('disable-background-networking')
  }
  // electron/main.ts:1401 (after tabSession.setUserAgent(cleanUa))
    if (IS_CLOUD_BROWSER) {
      tabSession.setSpellCheckerEnabled(false)
      session.defaultSession.setSpellCheckerEnabled(false)
    }
  // electron/main.ts:1866 (inside app.whenReady)
    if (!IS_CLOUD_BROWSER) void ensureMcpAppSandbox().catch((err) => console.error('MCP App sandbox startup error:', err))
  ```
- **Exact LOC Required:** `+8 / -0 / 1 mod` (net `+8`). Each guard targets a distinct headless subsystem (pre-ready switches, post-session spellcheck, and startup HTTP server); none can be combined without crossing lifecycle boundaries.
- **Impact & Tradeoffs / Caveats:** Saves steady-state VPS RAM, idle background network/TLS chatter, Hunspell dictionary download/CPU on Linux, and one listening loopback TCP server. Do **not** set `show: false` or `paintWhenInitiallyHidden: false` on `IS_CLOUD_BROWSER`: `electron-playwright-mcp` captures `WebContentsView` compositor surfaces attached to `mainWindow` (`main.ts:1245`).

---

### 6. Restrict `autoplayPolicy` on External Tabs to `'document-user-activation-required'` — `P1`

- **Native API & Docs Reference:** `WebPreferences.autoplayPolicy?: 'no-user-gesture-required' | 'user-gesture-required' | 'document-user-activation-required'` (`electron.d.ts:18369-18373`); `https://www.electronjs.org/docs/latest/api/structures/web-preferences`.
- **Current Gap in Ren:** `TabsManager.ensureView` (`electron/main.ts:805-813`) omits `autoplayPolicy`, inheriting Electron's default `'no-user-gesture-required'` — allowing every newly opened or agent-visited site to immediately decode video/audio without user interaction.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:812 (inside ensureView webPreferences)
          autoplayPolicy: 'document-user-activation-required',
  ```
- **Exact LOC Required:** `+1 / -0 / 0 mod` (net `+1`). A single `WebPreferences` option enforces Chrome's native autoplay policy across every external tab without touching command-line switches or shell voice/audio.
- **Impact & Tradeoffs / Caveats:** Prevents silent/audible autoplaying hero videos, news embeds, and ads from spiking CPU, software/hardware video decode, and battery. `'document-user-activation-required'` matches desktop Chrome so user clicks unlock embedded players cleanly (unlike `'user-gesture-required'`, which can break legitimate in-page player chains). Does **not** affect the main shell renderer (e.g., voice/Lyria audio).

---

### 7. Wire `powerMonitor` Lifecycle Events (`suspend`, `resume`, `lock-screen`, `unlock-screen`, `on-battery`, `on-ac`) — `P1`

- **Native API & Docs Reference:** `PowerMonitor` (`electron.d.ts:10469-10739`): `'suspend'` (`:10599`), `'resume'` (`:10542`), `'lock-screen'` (`:10478`), `'unlock-screen'` (`:10642`), `'on-battery'` (`:10522`), `'on-ac'` (`:10500`), `isOnBatteryPower()` (`:10732`), `setImageAnimationPolicy()` (`:17697`); `https://www.electronjs.org/docs/latest/api/power-monitor`.
- **Current Gap in Ren:** `powerMonitor` is not imported or used anywhere in `electron/`. Ren behaves identically on AC, low battery, locked screen, and pre-suspend.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:1 — add `powerMonitor` to existing 'electron' import (1 mod)
  // Module-level (near mainWindow/currentTheme):
  let powerPaused = false
  let onBattery = false
  const currentImagePolicy = () => (powerPaused ? 'noAnimation' : onBattery ? 'animateOnce' : 'animate')
  const syncPowerPolicy = () => tabsManager.applyPowerPolicy(currentImagePolicy())
  // Inside TabsManager:
    applyPowerPolicy(policy: 'animate' | 'animateOnce' | 'noAnimation'): void {
      for (const tab of this.tabs.values()) {
        if (tab.view && !tab.view.webContents.isDestroyed()) {
          tab.view.webContents.setImageAnimationPolicy(policy)
        }
      }
    }
  // Inside TabsManager.ensureView (after creating tab.view):
      tab.view.webContents.setImageAnimationPolicy(currentImagePolicy())
  // Inside app.whenReady().then(...):
    onBattery = powerMonitor.isOnBatteryPower()
    powerMonitor.on('suspend', () => { powerPaused = true; syncPowerPolicy() })
    powerMonitor.on('resume', () => { powerPaused = false; syncPowerPolicy() })
    powerMonitor.on('lock-screen', () => { powerPaused = true; syncPowerPolicy() })
    powerMonitor.on('unlock-screen', () => { powerPaused = false; syncPowerPolicy() })
    powerMonitor.on('on-battery', () => { onBattery = true; syncPowerPolicy() })
    powerMonitor.on('on-ac', () => { onBattery = false; syncPowerPolicy() })
    syncPowerPolicy()
  ```
- **Exact LOC Required:** `+19 / -0 / 1 mod` (net `+19`). Covers initial power read, all 6 lifecycle transitions, live tabs, and newly created tabs via one shared `currentImagePolicy()` helper.
- **Impact & Tradeoffs / Caveats:**
  - Verified `@platform` tags in Electron 39 `electron.d.ts`: `'on-battery'` is **`darwin` only** (`:10520`); `'on-ac'`, `'lock-screen'`, `'unlock-screen'` are **`darwin,win32`** (`:10498`, `:10476`, `:10640`); `'suspend'`, `'resume'`, and `isOnBatteryPower()` are **cross-platform**. On Linux desktop, `on-battery` won't fire, though startup `isOnBatteryPower()` still initializes `onBattery`.
  - Chromium caveat (`electron.d.ts:17689-17693`): `setImageAnimationPolicy` only affects *new* images unless `img.src` is reassigned — it eliminates ongoing animation decode cost for subsequent navigations/feeds with zero DOM injection.

---

### 8. React to Thermal & CPU Speed-Limit Throttling (`thermal-state-change`, `speed-limit-change`) — `P1`

- **Native API & Docs Reference:** `powerMonitor.on('thermal-state-change')` (`electron.d.ts:10620`, `PowerMonitorThermalStateChangeEventParams` `:22038`), `getCurrentThermalState()` (`:10711`), `on('speed-limit-change')` (`:10579`, `PowerMonitorSpeedLimitChangeEventParams` `:22031`); `https://www.electronjs.org/docs/latest/api/power-monitor`.
- **Current Gap in Ren:** No thermal or CPU-limit handling exists. Under thermal pressure (fan spin-up / OS throttling), Ren continues decoding animated images at full rate across all tabs.
- **Native Implementation (Direct as Written — extends Item 7):**
  ```ts
  // Module-level:
  let thermalThrottled = false
  const isSevereThermal = (s: string) => s === 'serious' || s === 'critical'
  // Update Item 7's currentImagePolicy (1 mod):
  const currentImagePolicy = () => (powerPaused || thermalThrottled ? 'noAnimation' : onBattery ? 'animateOnce' : 'animate')
  // Inside app.whenReady().then(...):
    if (process.platform === 'darwin') {
      thermalThrottled = isSevereThermal(powerMonitor.getCurrentThermalState())
      powerMonitor.on('thermal-state-change', ({ state }) => {
        const next = isSevereThermal(state)
        if (next !== thermalThrottled) { thermalThrottled = next; syncPowerPolicy() }
      })
    }
    powerMonitor.on('speed-limit-change', ({ limit }) => {
      const next = limit < 75 ? true : limit >= 85 ? false : thermalThrottled
      if (next !== thermalThrottled) { thermalThrottled = next; syncPowerPolicy() }
    })
  ```
- **Exact LOC Required:** `+13 / -0 / 1 mod` (net `+13`). Separates macOS-only `getCurrentThermalState`/`thermal-state-change` from cross-supported `speed-limit-change` with a 75%/85% hysteresis band so policy never oscillates.
- **Impact & Tradeoffs / Caveats:** Verified `@platform` tags: `thermal-state-change` and `getCurrentThermalState()` are `darwin` only (`:10618`, `:10709`); `speed-limit-change` is `darwin,win32` (`:10577`). `thermal-state-change` may emit the same state repeatedly (`:10612-10613`), which the `next !== thermalThrottled` check filters cleanly. Optional follow-up: pause macOS glass vibrancy (`electron/window-material.ts:64`) during `serious`/`critical` if WindowServer GPU remains hot.

---

### 9. Network-Aware Exponential Backoff & Suspend Pause for `desktopLink` — `P1`

- **Native API & Docs Reference:** `net.isOnline(): boolean` (`electron.d.ts:10003`); `powerMonitor` `'suspend'` / `'resume'` (`electron.d.ts:10599`, `:10542`); `https://www.electronjs.org/docs/latest/api/net`.
- **Current Gap in Ren:** `startDesktopLink` (`electron/main.ts:1720-1762`) respawns `venv/bin/python -m agent.desktop_link` on a fixed `LINK_RESTART_DELAY_MS = 2000` **forever** whenever it exits — even with Wi-Fi offline, laptop sleeping, or a broken venv/token (30 Python interpreter spawns per minute indefinitely).
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:1 — add `net` to existing 'electron' import (shared w/ Item 7)
  // After line 1720:
  const LINK_RESTART_MAX_MS = 60_000
  let linkRestartDelay = LINK_RESTART_DELAY_MS
  let linkRepo: string | null = null
  function scheduleDesktopLinkRestart(repo: string): void {
    if (appQuitting || powerPaused || linkRestartTimer) return
    const delay = linkRestartDelay
    linkRestartDelay = Math.min(linkRestartDelay * 2, LINK_RESTART_MAX_MS)
    linkRestartTimer = setTimeout(() => {
      linkRestartTimer = null
      startDesktopLink(repo)
    }, delay)
  }
  // Inside startDesktopLink(repo) (around line 1743):
    linkRepo = repo
    if (appQuitting || desktopLink) return
    if (powerPaused || !net.isOnline()) { scheduleDesktopLinkRestart(repo); return }
    const startedAt = Date.now()
  // Replace lines 1756-1760 inside child.once('exit'):
      if (Date.now() - startedAt > 30_000) linkRestartDelay = LINK_RESTART_DELAY_MS
      scheduleDesktopLinkRestart(repo)
  // Inside Item 7's suspend/resume handlers:
  // suspend: if (linkRestartTimer) { clearTimeout(linkRestartTimer); linkRestartTimer = null }
  // resume:  if (linkRepo && !desktopLink) { linkRestartDelay = LINK_RESTART_DELAY_MS; startDesktopLink(linkRepo) }
  ```
- **Exact LOC Required:** `+16 / -3 / 2 mod` (net `+13`). Exponential backoff (`2s → 4s → ... → 60s`), uptime reset (`>30s`), offline check, and suspend/resume cancellation are the minimum to prevent both spawn storms and missed reconnects after wake.
- **Impact & Tradeoffs / Caveats:** Reduces offline/failure CPU wakes by **30×** (from 30 spawns/min to 1 check/min). Per `electron.d.ts:9998-10001`, `net.isOnline() === false` is a strong offline signal while `true` is inconclusive (hence backoff stays active even when `isOnline()` returns `true` for captive portals or downed VPS). `net.isOnline()` requires `app` to be ready — satisfied because `startDesktopLink` runs inside `app.whenReady()` (`main.ts:1863`).

---

### 10. Smart Background-Tab Muting (`isCurrentlyAudible`, `setAudioMuted`, `audio-state-changed`) — `P1`

- **Native API & Docs Reference:** `WebContents.isCurrentlyAudible(): boolean` (`electron.d.ts:17432`), `setAudioMuted(muted: boolean): void` (`:17648`), `audio-state-changed` (`:15261`, `WebContentsAudioStateChangedEventParams` `:23024`); `https://www.electronjs.org/docs/latest/api/web-contents`.
- **Current Gap in Ren:** Detached tabs are never muted (`setAudioMuted` is never called in `electron/`). Delayed background JS/ad audio in inactive tabs wakes the OS audio mixer and hardware DAC continuously; on `IS_CLOUD_BROWSER`, per-tab muting provides defense-in-depth alongside `--mute-audio`.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:402-409 (TabRecord)
    allowBackgroundAudio?: boolean | undefined
  // Inside ensureView:
      if (IS_CLOUD_BROWSER) tab.view.webContents.setAudioMuted(true)
      tab.view.webContents.on('audio-state-changed', ({ audible }) => {
        if (!audible && !this.isTabDisplayed(tab.id)) {
          tab.allowBackgroundAudio = false
          if (tab.view && !tab.view.webContents.isDestroyed()) tab.view.webContents.setAudioMuted(true)
        }
      })
  // Inside syncVisibleViews detach block (lines 518-520):
          if (!existing.view.webContents.isDestroyed()) {
            existing.view.webContents.setBackgroundThrottling(true)
            if (IS_CLOUD_BROWSER || (!existing.allowBackgroundAudio && !existing.view.webContents.isCurrentlyAudible())) {
              existing.view.webContents.setAudioMuted(true)
            } else {
              existing.allowBackgroundAudio = true
            }
          }
  // Inside syncVisibleViews attach branches (replacing removed lines 537, 550, 573):
              if (!IS_CLOUD_BROWSER) fsTab.view!.webContents.setAudioMuted(false)
              if (!IS_CLOUD_BROWSER) tab.view!.webContents.setAudioMuted(false)
              if (!IS_CLOUD_BROWSER) tab.view!.webContents.setAudioMuted(false)
  ```
- **Exact LOC Required:** `+15 / -0 / 0 mod` (net `+15`). Preserving `allowBackgroundAudio` for already-playing tabs avoids breaking Spotify/music tabs while still silencing quiet tabs the moment they go background — and re-muting once playback finishes.
- **Impact & Tradeoffs / Caveats:** Prevents silent-to-loud background tabs (ads, auto-advancing video feeds) from keeping audio hardware active. Tradeoff: if Ren later adds a manual per-tab "Mute tab" button, guard the attach `setAudioMuted(false)` calls behind `!tab.userMuted`.

---

### 11. Flush DOMStorage on Quit/Suspend, Close `serveRenderer()`, and Merge Duplicate `will-quit` — `P1`

- **Native API & Docs Reference:** `session.flushStorageData(): void` (`electron.d.ts:12574`); `https://www.electronjs.org/docs/latest/api/session`.
- **Current Gap in Ren:**
  - `session.flushStorageData()` is never called on `defaultSession` or `SESSION_PARTITION` (`persist:default`) on quit or `suspend`, risking unwritten DOMStorage loss and LevelDB recovery churn on restart.
  - `serveRenderer()` (`electron/main.ts:1680-1714`) discards its `http.Server` instance, so it stays bound during `will-quit` shutdown.
  - Two separate `app.on('will-quit', ...)` listeners exist (`main.ts:1764` and `1875`).
- **Native Implementation (Direct as Written):**
  ```ts
  // Module-level (above serveRenderer, line 1680):
  let rendererServer: Server | null = null
  const flushSessions = () => {
    session.defaultSession.flushStorageData()
    session.fromPartition(SESSION_PARTITION).flushStorageData()
  }
  // Inside serveRenderer() (after line 1682 `const server = createServer(...)`):
    rendererServer = server
  // Inside single merged app.on('will-quit') (moving body of lines 1876-1880 into line 1764, deleting wrapper lines 1875 & 1881):
    rendererServer?.close()
    rendererServer = null
    flushSessions()
  // Inside Item 7's powerMonitor.on('suspend'):
    flushSessions()
  ```
- **Exact LOC Required:** `+10 / -2 / 0 mod` (net `+8`). Storing `rendererServer`, sharing `flushSessions()` across both `will-quit` and `suspend`, and folding the duplicate `will-quit` wrapper achieves clean teardown in minimal lines.
- **Impact & Tradeoffs / Caveats:** `flushStorageData()` is synchronous/fire-and-forget (`void`). Do **not** call `session.clearCache()` on exit — wiping the HTTP cache increases CPU, TLS, and network work on the next cold start.

---

### 12. Batch `tabs:get-context` Into One `executeJavaScript` Round-Trip — `P2`

- **Native API & Docs Reference:** `webContents.executeJavaScript()` (already used at `electron/main.ts:2317, 2320, 2323` and batched at `2352-2356`).
- **Current Gap in Ren:** `tabs:get-context` (`electron/main.ts:2316-2327`) executes 3 sequential `await webContents.executeJavaScript(...)` IPC calls, waking the renderer thread 3 separate times per attached-tab context fetch.
- **Native Implementation (Direct as Written):**
  ```ts
  // Replaces electron/main.ts:2316-2327 (12 lines -> 11 lines)
    try {
      const snap = await webContents.executeJavaScript(`(() => ({
        text: document.body?.innerText ?? '',
        html: document.documentElement?.outerHTML ?? '',
        metas: Array.from(document.querySelectorAll('meta[name], meta[property]')).map((n) => ({
          name: n.getAttribute('name') || n.getAttribute('property') || '',
          content: n.getAttribute('content') || '',
        })).filter((e) => e.name && e.content),
      }))()`) as { text?: string; html?: string; metas?: typeof metas } | null
      if (snap) { pageText = typeof snap.text === 'string' ? snap.text : ''; pageHtml = typeof snap.html === 'string' ? snap.html : ''; metas = Array.isArray(snap.metas) ? snap.metas : [] }
    } catch { /* Detached or restricted document. */ }
  ```
- **Exact LOC Required:** `+0 / -1 / 11 mod` (net `-1`). Matches `browser:get-panel-context`'s existing pattern while strictly shrinking `main.ts`.
- **Impact & Tradeoffs / Caveats:** Cuts IPC overhead and renderer wakeups by 3× on `tabs:get-context` (especially noticeable on throttled background tabs). All three DOM reads are same-document and fail together only if the document itself is detached/restricted.

---

### 13. Disable Built-In Spellchecker on Display-Only Overlay Sessions — `P2`

- **Native API & Docs Reference:** `session.setSpellCheckerEnabled(enable: boolean): void` (`electron.d.ts:12888`); `WebPreferences.spellcheck` defaults to `true` (`electron.d.ts:18558`).
- **Current Gap in Ren:** `ron-repair-surface` (`electron/repair-surface.ts:156`) and `ron-split-drop-surface` (`electron/split-drop-surface.ts:389`) are isolated, non-editable visual overlays yet initialize Electron's default spellchecker on each partition. (`context-surface.ts` is intentionally excluded because it hosts interactive UI controls.)
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/repair-surface.ts:157
      surfaceSession.setSpellCheckerEnabled(false)
  // electron/split-drop-surface.ts:390
        dropSession.setSpellCheckerEnabled(false)
  ```
- **Exact LOC Required:** `+2 / -0 / 0 mod` (net `+2`). One call immediately after each `session.fromPartition(...)`.
- **Impact & Tradeoffs / Caveats:** Avoids Hunspell dictionary init/memory per partition on Windows and Linux. On macOS, dictionary downloads are already a no-op because Electron uses the OS spellchecker (`electron.d.ts:12881-12882`), so this is safe cross-platform.

---

### 14. Skip `ScreenAccessSurface` 1s `setInterval` Poll While Locked — `P2`

- **Native API & Docs Reference:** `powerMonitor.getSystemIdleState(idleThreshold: number): 'active' | 'idle' | 'locked' | 'unknown'` (`electron.d.ts:10719`); `https://www.electronjs.org/docs/latest/api/power-monitor`.
- **Current Gap in Ren:** `electron/screen-access-surface.ts:143-145` polls `systemPreferences.getMediaAccessStatus('screen')` every 1000ms continuously while the helper window is open, even when the screen is locked and Privacy & Security cannot be changed.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/screen-access-surface.ts:7 — add `powerMonitor` to existing 'electron' import (1 mod)
  // electron/screen-access-surface.ts:144 (inside setInterval callback)
        if (powerMonitor.getSystemIdleState(60) === 'locked') return
  ```
- **Exact LOC Required:** `+1 / -0 / 1 mod` (net `+1`). Reuses the existing timer with a single lock-state guard; avoids extra `powerMonitor` listener teardown code.
- **Impact & Tradeoffs / Caveats:** Stops 60 TCC permission queries/min while locked. Checking `'locked'` (not `'idle'`) ensures an unlocked user dragging the icon into System Settings still auto-closes within 1 second.

---

### 15. Add 3-Minute `.unref()` Idle Timeout to Abandoned `oauthServer` Listener — `P2`

- **Native API & Docs Reference:** Node `http.Server.close()` / `Timeout.unref()`. Matches renderer's `OAUTH_TIMEOUT` (3 minutes, per `AGENTS.md`).
- **Current Gap in Ren:** `electron/main.ts:1903-1932` binds an ephemeral loopback HTTP server for Supabase PKCE OAuth with no expiry. If the user closes the sign-in tab without finishing auth, the server listens indefinitely until the next sign-in attempt or app quit.
- **Native Implementation (Direct as Written):**
  ```ts
  // electron/main.ts:1903
  let oauthTimeout: NodeJS.Timeout | null = null
  const clearOauthTimeout = () => { if (oauthTimeout) { clearTimeout(oauthTimeout); oauthTimeout = null } }
  // Inside will-quit (line 1771), oauth replace (line 1907), and callback complete (line 1917):
    clearOauthTimeout()
  // After line 1928 (`oauthServer = server`):
    oauthTimeout = setTimeout(() => { server.close(); if (oauthServer === server) oauthServer = null; oauthTimeout = null }, 180_000).unref()
  ```
- **Exact LOC Required:** `+6 / -0 / 0 mod` (net `+6`). One shared cleanup helper called at all 3 existing close sites plus a single `.unref()` timer prevents timer leaks and never keeps the Node event loop alive on exit.
- **Impact & Tradeoffs / Caveats:** Reclaims socket/memory from abandoned sign-in flows after 3 minutes; strictly matches `authStore.loginWithOAuth`'s existing 3-minute timeout so valid flows are unaffected.

---

## Chromium 142 Switches Audit (Electron 39.8.10)

| Switch / Feature | Status in Electron 39 | Recommendation for Ren |
|---|---|---|
| `disable-background-timer-throttling` | Supported | **Do NOT add.** Defeats timer throttling globally across all hidden/minimized windows and burns battery. |
| `disable-renderer-backgrounding` | Supported | **Do NOT add.** Prevents OS process priority lowering on invisible renderers. |
| `CalculateNativeWinOcclusion` | **Enabled by default** on Windows (Chromium 142) | **Leave enabled.** Do not pass `--disable-features=CalculateNativeWinOcclusion` unless diagnosing a specific blank-frame/fullscreen bug on Windows. |
| `MacWebContentsOcclusion` | Re-enabled in Electron 37–39 with embedder fixes | **Leave enabled.** Only test disabling if macOS Stage Manager / occlusion freeze regressions appear. |
| `autoplay-policy` | Supported (`no-user-gesture-required` default in Electron) | Prefer per-tab `webPreferences.autoplayPolicy: 'document-user-activation-required'` (**Item 6**) over global CLI switch so shell audio stays unaffected. |
| `mute-audio` | Supported | **Add when `IS_CLOUD_BROWSER`** (**Item 5**). Prevents headless ALSA/PulseAudio mixer CPU under Xvfb. |
| `disable-background-networking` | Supported | **Add when `IS_CLOUD_BROWSER`** (**Item 5**). Stops Safe Browsing/CRLSets/metrics background pings on VPS. |
| `disable-gpu`, `disable-gpu-compositing`, `disable-software-rasterizer` | Supported | **Already set** when `DISABLE_GPU` (`electron/main.ts:52-57`). Note Chromium 142 may still spawn an idle utility GPU process; expected behavior. |

---

## Explicitly Rejected / Non-Applicable APIs

- **`webContents.setFrameRate(fps)` (`electron.d.ts:17680-17683`):** Only applies *"If offscreen rendering is enabled"*. None of Ren's `BrowserWindow` or `WebContentsView` instances use `offscreen: true`, so calling `setFrameRate()` would be a silent no-op. Switching interactive tabs to OSR would sacrifice native scrolling, hardware video, and compositor fidelity.
- **`utilityProcess.fork()` (`electron.d.ts:14965-14973`):** No persistent CPU-bound Node.js work exists in `electron/`. `agent.desktop_link` is Python (`child_process.spawn`), `serveRenderer()` and `mcpAppSandbox` are tiny loopback I/O-bound HTTP servers, and `jpegDataUrl` (`main.ts:2405`) operates on Electron's main-process `NativeImage` (moving it would require IPC bitmap serialization overhead). Revisit `utilityProcess.fork()` only if periodic JS indexing/parsing workers are later added.
- **`session.clearCache()` (`electron.d.ts:12464`):** Clearing HTTP/code cache on exit increases CPU, TLS, and bandwidth on subsequent launches — counterproductive for efficiency.
- **`visualEffectState: 'active'` (`electron/main.ts:1256`):** Forces macOS WindowServer vibrancy blur compositing on Glass/split views even while unfocused. Switching to `'followWindow'` saves GPU/power when another app is in front, but intentionally trades off the design requirement documented at `main.ts:1253-1255` — left as a product decision rather than counted above.
- **`quickAgentWindow` destroy-on-blur:** Keeping `quickAgentWindow` resident (`main.ts:1539`) trades ~1 idle throttled renderer process for instant `Alt+Space` launch latency; destroying on blur is only worth considering under tight RAM constraints.

---

## Total LOC Rollup

| Scope | Items | Added | Deleted | Modified | Net LOC |
|---|---|---|---|---|---|
| **P0 only** | #1–#5 | `+12` | `-6` | `9` | **`+6`** |
| **P0 + P1** | #1–#11 | `+86` | `-11` | `13` | **`+75`** |
| **All items** | #1–#15 | `+95` | `-12` | `25` | **`+83`** |
