# AGENTS.md — Ron Browser Rebuild

Guidance for AI coding agents working in this repository. Assume the reader knows nothing about the project.

## Project overview

**Oubli** is a local-first, agentic desktop browser (the repository, code, routes and storage keys predate the name and keep the `ron` spelling; see *Brand: Oubli*). It combines:

- an **Electron** main process (`electron/`) that owns native browser tabs (`WebContentsView`) and embeds browser automation via the sibling package `electron-playwright-mcp` (a `file:../electron-playwright-mcp` dependency — `npm install` fails without that checkout);
- a **React 19 + TypeScript renderer** (`src/`) that acts as the browser chrome (tab bar, URL bar, agent panel, projects/issues boards, onboarding);
- a **Python FastAPI backend** (`agent/api/`, "Ron Browser API" v4.0.0) built on the **commit-pinned Strands Python SDK** (`deploy/prepare-strands.sh`), which owns all agent sessions, tools, providers, and streaming.

The three processes run separately and communicate over localhost HTTP/SSE. There is also a 24/7 VPS deployment (`deploy/`) where the backend and a headless Electron "cloud browser" run under systemd and the Mac reaches them over an SSH tunnel.

## Direct native APIs (mandatory for all voice & text agents)

**All agents — whether voice or text — MUST use direct native API calls.** No exceptions.

What is live on `main` and every VPS deployment (keep all of it intact):
- **Direct native LLM SDKs (text & voice):** `RonMistralModel` (`strands.models.mistral.MistralModel`, never the `/v1/responses` preview), Anthropic (`AnthropicModel` / `AsyncAnthropic`), OpenAI (`OpenAIResponsesModel`), Google Gemini (`GeminiModel` and `GoogleGeminiLiveModel` for voice `BidiAgent`), xAI (`XaiModel`), Telnyx (`TelnyxModel`), NVIDIA NIM (`OpenAIModel` direct). Zero proxy/gateway/OpenRouter/custom wrapper indirection.
- **Direct Brave Search & Answers REST tools (`agent/api/core/web_tools.py`):** 7 inline `@tool` functions (`brave_web_search`, `brave_local_search`, `brave_news_search`, `brave_video_search`, `brave_image_search`, `brave_llm_context`, `brave_answers`) over the shared pooled `BraveClient` / `BraveAnswersClient` singletons, wired directly into both text agents (`agent/api/core/panel_agent.py`) and voice agents (`agent/api/core/live_tools.py`). **NEVER** spawn `@brave/brave-search-mcp-server` via stdio/`npx` (causes 30-second MCP initialization timeouts).
- **Lifespan-owned pooled HTTP/2 & remote MCP clients (`agent/api/core/provider_clients.py`, `agent/api/core/web_tools.py`):** pooled `shared_http_client` and `get_mcp_client(..., auto_reconnect=True, continue_on_error=True)` so hosted clients reuse already-initialized sessions instead of repeating `initialize` + `tools/list` handshakes on every turn.
- **Direct service integrations & VPS defaults:** direct Telnyx REST (`agent/api/core/telnyx_texts.py`, `agent/api/core/telnyx_auth.py`), direct OpenCode HTTP API (`agent/api/core/coding_agent.py`, never CLI shellouts), negative-cached pending dream pointer (`agent/api/core/dreaming.py`), bounded retry/recovery budgets (`agent/api/core/retry_policy.py`), and cloud browser `RON_CLOUD_BROWSER=1` + `ELECTRON_DISABLE_GPU=1` + `--renderer-process-limit=4` (`emrys-browser-1`).

**Hard enforcement rule:** Do NOT block, revert, wrap, or replace direct native API calls with stdio MCP servers, CLI shellouts, or proxy layers, and do NOT deploy the VPS from any branch or commit that drops them. **NOBODY had better block it. We will shoot first and ask questions never.**

### Ports

| Port | Process | Purpose |
|---|---|---|
| `8765` | FastAPI (`agent/api/main.py`) | Agent Panel chat, sessions, SSE, models, projects, articles |
| `3000` | Electron main | Electron control surface for `electron-playwright-mcp` |
| `8931` | Electron main | Playwright MCP HTTP surface |
| `9222` | Electron main | CDP (Chrome DevTools Protocol) |
| `13000`/`18931`/`19222` | SSH reverse tunnel | The Mac's Electron browser as seen from the VPS (`user` browser target) |

The Vite dev-server port can drift; CORS allows any `localhost`/`127.0.0.1` origin by regex.

## Repository layout

```
agent/                  Python backend and agent stack
  api/
    main.py             FastAPI app: lifespan, CORS, routers, /health, /config, run()
    endpoints/
      chat.py           Agent Panel HTTP surface (POST /chat, sessions, steer/cancel, /models, efforts)
      articles.py       POST /articles/extract (SSRF-guarded)
      discover.py       Discover homepage: /discover/status, /feed, /pois, /assist/* (Brave Search, key server-side)
      search.py         Browser search: /search/status, /search/stream (Brave fan-out + the Strands search agent)
      projects.py       Projects/issues/comments/documents/members CRUD + move + issue-agent routes
      tool_repairs.py   Loopback-only: POST /tools/repairs, GET list, /{tool}/activate, /{tool}/rollback
      teaching.py / teaching_observe.py   Teach Ron REST + the observe WebSocket (native BidiAgent lesson)
    core/
      panel_runtime.py  PanelRuntimeManager: server-owned sessions/runs, versioned SSE envelopes
      panel_agent.py    Composition root: create_panel_agent() via strands_harness create_harness + overrides
      use_skill.py      The use_skill agent tool every agent carries: a copy of the harness subagent, one preset per skill
      panel_browser.py  Browser targets (user/cloud) and browser_client_factory (native MCPClient)
      panel_tools.py    PanelToolCatalog, ManagedMCP, core native strands.vended_tools (read/write/edit/shell/http_request), vendored tool loading
      memory.py         Long-term memory: native FileMemoryStores (facts/remember/feedback/tasks + project/issue), MemoryManager config
      tool_observation.py  Provenance, redaction, trace_attributes, and evals exporter helpers for tool_repair (native Strands ToolExecutor owns telemetry/metrics)
      harness_agents.py Specialist agents: create_harness from the harness portable config, Supabase harness_agents, A2A at /a2a/agents/<id>
      tool_repair.py    CAT-50/51: per-user tool fixer (trigger hook, harness child in a DockerSandbox, user-scoped revisions, activate/rollback)
      panel_storage.py  HuggingFace Buckets storage, live and shared by every process (SearchStrategy, xet-hash cache, ensure_bucket), journal + long-term stores, memory config
      provider_clients.py  Lifespan-owned HTTP/2 shared_http_client, Supabase and MCP clients + async startup metadata warm-up (model SDK clients are not pooled)
      context_windows.py   each model's real context window from startup-warmed provider metadata (cached_context_window in build_model)
      panel_a2a.py      Native Strands A2A server/client (mounted by default at PANEL_A2A_URL)
      a2a_tools.py      A2A client tools for EVERY Ron agent (strands_tools A2AClientToolProvider over the panel server + RON_A2A_AGENTS)
      brave_search.py   BraveClient (shared token bucket, typed BraveSearchError), DiscoverItem normalizers, build_feed
      search_agent.py   Browser search Agent API client: level→preset requests (model always overridden), shopping frozen config, SSE normalizer
      issue_agents.py   Durable per-issue agents (A2A + SnapshotSessionManager + GoalLoop + issue/comment tools)
      project_agent.py  The per-project agent's prompt + tools (read/create/edit issues, add issue context/comments), bound to the caller's own project credential
      workspace_tools.py  Oubli's workspace tools (projects, issues, personal + project documents, move, issue links), bound to the caller's own project credential
      media_understanding.py  media_tools: view_media (multimodal lead sees media itself) / understand_media (RON_MEDIA_MODEL), attachment download, HTML<->Markdown
      media_capabilities.py   which inputs a lead model accepts, from the provider's own catalogue or model docs
      projects.py / guest_projects.py   Supabase RLS persistence / guest SQLite workspaces
      config.py         All env-driven config; loads .env from repo root
    configs/            Per-provider Strands Agent Config JSON (name/prompt/tools only)
    requirements.txt    Authoritative Python pins (requirements-full.txt is NOT)
  tools/strands_tools/  Vendored tool library (loaded via tool_catalog; keep OFF sys.path)
  tests/                pytest suite (see Testing)
  docs/                 panel-storage.md + vendored Strands SDK reference docs (ground truth)
  sops/               Native Agent SOPs (`learning-a-new-skill`, `repairing-a-broken-tool`, ...) loaded in-process via strands_agents_sops.utils.load_external_sops
  prompts/, templates/, docker/, MemoryOpenSource/   Supporting assets
electron/
  main.ts               Main process: TabsManager, WebContentsView tabs, MCP registration, IPC
  preload.ts            contextBridge window.electron API (no automation here by design)
  agent.md              Electron runbook (automation boundaries)
src/                    React renderer (browser chrome + agent panel)
  lib/panel-stream.ts   SSE protocol core (PanelEvent envelopes, parser, reducer, hydration)
  lib/api-base.ts                        VITE_API_BASE_URL (default localhost:8765); electron:dev sets one origin for the whole UI
  components/agent-panel/usePanelChat.ts Panel chat client (uses api-base)
  api/, components/, context/, hooks/, layouts/, pages/, stores/, types/, utils/
data/                   Static JSON datasets used by the UI
deploy/                 VPS + local-tunnel deployment (see Deployment)
docs/                   panel-runtime.md (pinned runtime boundary doc), browser-mcp.md, deploy-vps.md, ...
supabase/migrations/    SQL migrations (projects, users, issues, issue agents, harness agents, songs, playlists, threads, documents, issue attachments, issue context, issue comments, personal documents, project members, agent schedules + runs)
tests/issue-ron/        Standalone harness for the issue-Ron feature (not part of node:test runs)
mcp.json                MCP server entries for electron-playwright-mcp / user_browser / cloud_browser
electron.vite.config.ts Three build targets (main, preload, renderer) + aliases
tsconfig.json           Strict TS; paths must mirror the vite aliases
pyrightconfig.json      Points at venv/ (Python 3.14 site-packages)
```

## Commands and setup

- Use `venv/`, not `.venv/`; npm scripts and Pyright target it. Python dependencies come from `agent/api/requirements.txt`.
- Before installing Python requirements, run `bash deploy/prepare-strands.sh` from the repo root. It clones GitHub directly into `agent/api/core/harness-sdk` at `7e5722136c5ecb80fd706a0d554a1cd0839f497a` (`python/v1.68.0`, the same commit as `harness-python/v0.6.0`: `strands-py`, `harness-py`, `team`, Bidi docs), unpatched; requirements install both `strands-py` and `harness-py` editable. The clone is ignored and reconstructed idempotently. Never copy files from the sibling BidiAgent checkout or prepend its path to `sys.path`.
- `npm install` requires the sibling `../electron-playwright-mcp` package (`file:` dependency).

```bash
npm run electron:dev   # kills stale dev listeners (never the SSH tunnel), then Electron; agents on VPS :8765 when tunneled; optional local Python on 8766 for Live if VPS lacks /bidi
npm run dev:vite       # Electron/renderer only; kills :3000/:8931/:9222 unless RON_DEV_SKIP_PORT_KILL=1
npm run dev:backend    # local API only on 127.0.0.1:8765 (API_HOST/API_PORT override); prefer electron:dev so VITE_* matches
npm run build          # dist/electron + dist/renderer
npm run start          # built Electron app
npm run typecheck      # tsc -b tsconfig.elevenlabs.json && tsc --noEmit
./venv/bin/python -m pytest agent/tests -q
./venv/bin/python -m pytest agent/tests/test_chat.py::test_health
node --experimental-strip-types --test src/lib/panel-stream.test.ts   # renderer tests
shellcheck deploy/*.sh deploy/local/*.sh
```

- Manual Electron launches require `unset ELECTRON_RUN_AS_NODE`; the npm scripts handle this.
- `npm run electron:dev` (`deploy/local/electron-dev.sh`) probes `localhost:8765` and sets **`VITE_API_BASE_URL`**, **`VITE_LIVE_API_BASE_URL`**, and **`VITE_SEARCH_API_URL`** (only when needed). With the SSH tunnel up, **8765 is the VPS** — panel, discover, **search**, projects, memory, and (after deploy) live/teaching all use that origin unless a route is missing and a **8766** sidecar is started. **Do not** pin `VITE_*_URL` in `.env.development.local` (it overrides the script and causes dead-port 404s). Built apps default to `http://localhost:8765`. Guest issue API pinning (`ron-project-api-url-v1`) remains authoritative when set.
- Pyright is not installed in `venv/`; use `npx -y pyright@latest <files>`. `panel_agent.py`, `panel_tools.py`, and `chat.py` carry pre-existing pyright errors — compare error sets against the previous commit rather than requiring zero.
- Fresh venvs must pin `fastmcp[apps]==3.4.0` (the `apps` extra brings `prefab-ui`, which `electron_playwright_mcp.server` imports via `fastmcp.apps.approval`; without it every browser-tool load fails with "unhandled errors in a TaskGroup") and `mcp==1.26.0` **before** `pip install --no-deps -e ../electron-playwright-mcp`: its unbounded `fastmcp>=3.2.0` resolves to fastmcp 4 / mcp 2.2, which violates Strands' `mcp<2.2` pin and removes `fastmcp.tools.tool`. `deploy/vps-install.sh` does this and runs `pip check`.
- Core file/shell/HTTP tools use Strands' native `strands.vended_tools` (`read`, `write`, `edit`, `shell`, `make_http_request`); `strands-agents-tools` stays `>=0.8.5,<0.9` for legacy `mcp_client`, `environment`, `load_tool`, and `a2a_client`. `pytest` and `pytest-asyncio` are pinned in `agent/api/requirements.txt`.
- Key Python pins: Strands source SHA above with `a2a,mistral,openai,anthropic,gemini,bidi-google` extras, `supabase==2.31.0`, `strands-harness==0.1.2`, `strands-agents-evals==1.4.0`, `strands-xai==0.6.1`, `mcp==1.26.0`, `openai==2.50.0`, `anthropic==0.76.0`, `google-genai==2.34.0`, `elevenlabs==2.75.0`, `telnyx==4.193.0`, `pydantic==2.12.5`, `huggingface_hub==1.20.1`, `playwright==1.57.0`, `a2a-sdk==0.3.22`.

## Runtime architecture and boundaries

These boundaries are load-bearing; do not casually cross them. `docs/panel-runtime.md` is the pinned authoritative reference.

Every boundary is described in full in `docs/agents-reference.md` (this section there, word for word), which is not
loaded into every session, to keep these instructions short. Before you change a part of the runtime, read its entry
there. It covers 57 parts, among them the panel runtime, sessions and respawn, memory and the second brain,
tools, Squad, spreadsheets, Build, voice, providers and the browser.

## Testing

- **Live screen/camera transport (current contract)**: `VoiceAgent.tsx` samples its preview at 1 fps through `src/lib/bidi-recording.ts` (JSON `realtime_input.video{format: jpeg, source.bytes: base64}`); `LiveSocketInput` keeps the newest frame and sends it as a Strands `ImageBlock` when sharing starts and with each typed message (see *Voice / Gemini Live*). Binary packets from older renderers get one `unsupported_video` warning per socket. Regression coverage: `agent/tests/test_live_io.py`.

- **Python**: `./venv/bin/python -m pytest agent/tests -q`. Suite map:
  - `test_chat.py` — guards, model catalogue, effort caching (mock the six live generation probes from `/models/{model_id:path}/efforts`).
  - `test_panel_runtime.py` — native runtime integration: sessions, SSE envelopes, replay, steering, interrupts, snapshots.
  - `test_panel_tools.py` — tool catalog, vendored imports, MCP management.
  - `test_panel_composition.py` / `test_panel_api.py` / `test_panel_end_to_end.py` — composition root and HTTP→Strands→SSE integration, fully offline.
  - `test_panel_browser.py` — browser targets, `BrowserAvailabilityHook`, `mcp.json` parity.
  - `test_panel_storage.py` / `test_memory.py` / `test_tool_observation.py` / `test_tool_repair.py` — HF bucket storage (live reads/writes, xet-hash cache) and local `LocalFileStorage` + `Bm25SearchStrategy`, native memory stores, facts extraction on a scripted `aux_model`, tasks-free injection, the `/memory` API, lazy failure-only provenance/redaction + native `event_loop_metrics`, per-user tool repair (`agent/tests/evals/` is the on-demand paid eval).
  - `test_panel_prompt.py` — per-browser system-prompt composition.
  - `test_discover.py` — Brave-backed Discover feed: normalizers, per-section error isolation, rate limiter, plan-entitlement mapping, HTTP surface (`httpx.MockTransport`, no network).
  - `test_search.py` — browser search fan-out: level→preset request builders (model override, shopping frozen config + domain filter), Agent API SSE parser, endpoint fan-out and per-source error isolation, key non-leakage.
  - `test_teaching_observe.py` / `test_teaching_learning.py` / `test_teaching_journal.py` / `test_teaching_approval.py` / `test_native_sop.py` — observe socket (pass-through frames with no synthetic turns, silent prompt, `finish_demo` debrief without a timer, graceful stop, refusals, SOP seed), capability discovery, implementation/questions, demonstration, approval guards.
  - `test_harness_agents.py` — specialist agents: portable config storage via the supabase client, sign-in, construction check, native A2A round trip, a panel session that talks to a stored specialist directly.
  - `test_panel_providers.py`, `test_telnyx_model.py`, `test_xai_model.py`, `test_mistral_model.py`, `test_issue_agents.py`, `test_issue_chat.py`, `test_issue_comments.py`, `test_personal_documents.py`, `test_project_members.py`, `test_workspace_tools.py`, `test_guest_projects.py`, `test_projects_api.py`, `test_articles.py`, `test_grid.py`.
  - Tests run offline against the real installed Strands SDK; mock provider clients and network I/O.
- **Renderer**: colocated `node:test` files with TS type stripping, e.g. `node --experimental-strip-types --test src/lib/panel-stream.test.ts` (also `src/lib/articles.test.ts`, `src/lib/discover-profile.test.ts`, `src/lib/discover-feed.test.ts`, `src/lib/search-api.test.ts`, `src/lib/issue-*.test.ts`, `src/lib/project-*.test.ts`, `src/lib/panel-chat.test.ts`, `src/lib/grid.test.ts`, `src/stores/*.test.ts`). `tests/issue-ron/` is a separate standalone harness.
- **Shell**: `shellcheck deploy/*.sh deploy/local/*.sh`.
- Live Supabase RLS and VPS behavior need separate acceptance tests; unit tests use SQLite/in-memory doubles.

## Code style and conventions

- **Zero custom wrappers.** There are to be absolutely zero custom wrappers in any implementation. All implementations
  are direct, unless the specific SDK itself provides the wrapper as its native way.
- **TypeScript**: strict mode; `noUnusedLocals`/`noUnusedParameters` — unused symbols fail `npm run typecheck`. Keep `@/*` and `@catalyst/*` aliases synchronized in `tsconfig.json` and `electron.vite.config.ts`. `src/components/ai-elements/theapp` is excluded from typechecking.
- **Renderer state**: Zustand 5 stores in `src/stores/` (many persisted to localStorage). UI kit: Tailwind 3 + shadcn (`components.json`) + Radix/Headless UI + the Catalyst kit (`@catalyst`).
- **Python**: follow the existing module style in `agent/api/`; env-driven config lives in `agent/api/core/config.py` (loads `.env` from the repo root). Ground Strands work in `agent/docs/strands/` and the installed SDK, not assumptions.
- Make minimal changes; don't refactor adjacent code. Update this file, `docs/agents-reference.md` and `docs/` when you change commands, ports, boundaries, or deployment.

## Security considerations

- **Sign-in entry point**: guests get a toolbar **Sign in** button (`UserMenu.tsx`; signed-in users get the avatar menu with Sign Out) and the music deck's own Sign in buttons; all go through `src/lib/sign-in.ts` (`openSignIn()` sets `#signin`, which `App.tsx` renders as `SignInPage` with `onContinueAsGuest`, and clears automatically once `isAuthenticated`). `isGuestUserId` (`default`, `guest:*`, `dev-user`) is the renderer's guest test — the former SignInPage dev bypass that faked a `dev-user` account was removed because it passed renderer checks but failed every owner-scoped backend call. Email+password and sign-up hit the live Supabase project; OAuth is below.
- **Music deck visibility**: `shouldShowMusicDeck` (`liveMusicStore.ts`) — the deck mounts only when a Lyria session is connected/playing/paused, a recorded take awaits save/discard, or there is a music error; a Live session that merely *could* play music shows nothing. Guests see the prompts and a Sign in button; transport/save stay disabled.
- **Social sign-in (desktop OAuth)**: `loginWithOAuth` asks `electron/main.ts` for a one-shot loopback URL (`http://127.0.0.1:<port>/auth/callback`, RFC 8252 §7.3), calls `signInWithOAuth({ skipBrowserRedirect: true, redirectTo })`, leaves the sign-in screen, and opens that https URL as a Ron tab (`tabs.create` + `switch`). Provider `window.open` popups already become tabs (`setWindowOpenHandler`). The loopback listener relays the callback as `deep-link`; the renderer exchanges the code and closes the sign-in tab. **Google and GitHub do not see the loopback URL.** Probed 2026-10-15: `GET /auth/v1/authorize` on project `goyzjhwgstvmgaykmnwi` 302s to each provider with `redirect_uri=https://goyzjhwgstvmgaykmnwi.supabase.co/auth/v1/callback`. Google answers `redirect_uri_mismatch` (`flowName=GeneralOAuthFlow`) and GitHub answers "The redirect_uri is not associated with this application" because that exact callback is not registered on the OAuth client configured in the Supabase dashboard (Google: Web client, Authorized redirect URIs; GitHub: OAuth App, Authorization callback URL). Registering the loopback URL on Google or GitHub does not fix it. After the provider accepts, Supabase redirects to the loopback URL only if it is allowed — the dashboard needs `http://127.0.0.1:*/auth/callback` (Authentication → URL Configuration) or it falls back to the Site URL silently. `authStore.loginWithOAuth` reports `OAUTH_TIMEOUT` after 3 minutes without a callback. Microsoft (`azure`) is not enabled on this project.

- Secrets (provider API keys, Supabase, AWS) live only in `.env` locally and `/etc/ronbrowser/ron.env` on the VPS; `deploy/ron.env.example` has placeholders. Never sync `.env` (`deploy/sync-to-vps.sh` excludes it).
- `endpoints/articles.py` is SSRF-guarded: public HTTPS only, `MAX_BYTES = 2_000_000`, extracted content prefixed as untrusted.
- Projects API uses Supabase RLS with bearer tokens; guest workspaces use an `x-ron-workspace` 64-hex header hashed (sha256 → uuid5) into an identity, persisted in local SQLite (`guest_projects.py`).
- Electron IPC handlers validate the sender origin (`validateIpcSender`); the renderer window is sandboxed and automation is reachable only via localhost MCP servers.
- Core agent tools (`shell`, `editor`, `http_request`) execute on the host with no sandbox — treat agent output as trusted code execution.
- On the VPS only SSH is public; the API binds `127.0.0.1:8765` and tunnel listeners stay on loopback. Chromium's sandbox stays enabled on the server (setuid chrome-sandbox via the two sudoers rules written by `vps-bootstrap.sh`).

## Deployment

`deploy/` holds the 24/7 VPS layout; see `docs/deploy-vps.md`.

```bash
RON_VPS_HOST=<host> bash deploy/sync-to-vps.sh            # rsync repo + ../electron-playwright-mcp to /opt/ron (never .env)
ssh ron@<host> bash /opt/ron/RonBrowserRebuild/deploy/vps-install.sh   # venv, pins, npm builds, chrome-sandbox bit
RON_VPS_HOST=<host> bash deploy/local/install-tunnel.sh    # launchd SSH tunnel on this Mac
SUPABASE_DB_URL=postgresql://... bash deploy/apply-migrations.sh [--dry-run]   # pending supabase/migrations/*.sql, ledger public.ron_migrations
```

- **A backend change is not done until it is on the VPS**: `sync-to-vps.sh`, `sudo systemctl restart ron-api`, then confirm through the tunnel (`curl localhost:8765/health`, a `/bidi` `ready` frame). `npm run electron:dev` talks to the VPS, so local-only changes are invisible to the app. Schema changes need `deploy/apply-migrations.sh` with `SUPABASE_DB_URL` (direct Postgres; the REST API cannot run DDL) — it records applied files in `public.ron_migrations` and skips migrations whose first table already exists. The ledger has RLS on and no `anon`/`authenticated` grants (`017_ron_migrations_lockdown.sql`; the script re-applies that on every run), so it is invisible to the Data API.

- `deploy/vps-bootstrap.sh` — idempotent root bootstrap (Ubuntu; firewall opens only SSH; seeds placeholder env).
- systemd units (`deploy/systemd/`): `ron-api.service` (FastAPI on `127.0.0.1:8765` via `API_HOST`/`API_PORT`) and `ron-browser.service` (headless Electron under `xvfb-run`).
- The Mac tunnel (`deploy/local/tunnel.sh`): `-L 8765` brings the VPS agent API to `localhost:8765`; `-R 13000/18931/19222` exposes this Mac's Electron to the VPS as the `user` browser target. **`npm run electron:dev` expects this tunnel for normal agent work** (HF memory, 24/7 backend). It never kills `ssh` on 8765; it clears stale local Python on 8766 and Electron ports 3000/8931/9222 before starting. **Tunnel failure mode**: if this Mac's side dies without a FIN (sleep, network change), the VPS `sshd` keeps the old session's `-R` listeners for ~6 min (`ClientAliveInterval 120 × 3`); with `ExitOnForwardFailure` every launchd retry then logs `remote port forwarding failed for listen port 13000` and **nothing listens on 8765**, so every agent, Live, search and the cloud-browser picker fail at once. `tunnel.sh` now runs a pre-flight that `sudo kill`s the sshd holding 13000/18931/19222 before connecting; manual recovery is `launchctl kickstart -k gui/$(id -u)/com.ronbrowser.tunnel`, log at `~/Library/Logs/ronbrowser-tunnel.log`. **Split-port failure mode (2026-10-21)**: a local dev API that grabs `127.0.0.1:8765` while the tunnel is down (e.g. `npm run dev` during a network blip) keeps it; the reconnecting tunnel logs `bind [127.0.0.1]:8765: Address already in use` and binds **only `[::1]:8765`**, so `localhost:8765` is two backends — panel answers twice (`/chat` on one, `/sessions`/`events` replay on the other), `/bidi` lands on the keyless local Python and never sends `ready`, Discover reports Brave `not_configured`. **8765 is the tunnel's by policy, not first-come**: when `com.ronbrowser.tunnel` is loaded in launchd, `resolve-dev-api-port.sh` and `electron-dev.sh` always put the local API on 8766 (and route the UI there when the tunnel is down), and `tunnel.sh`'s Mac-side pre-flight evicts this repo's `agent/api/main.py` from 8765 (argv + physical cwd match) and refuses to start over any other process. Diagnose with `lsof -nP -iTCP:8765 -sTCP:LISTEN`: the only acceptable owner is one `ssh` pid on both `127.0.0.1` and `[::1]`.
