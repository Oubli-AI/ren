# CLAUDE.md

<!-- Tim's standing rules. Keep this section word for word the same in Oubli-AI/ren and Oubli-AI/ren-mobile. HTML comments like this one are stripped before Claude reads the file. -->
## Tim's rules

Tim owns Oubli desktop and Oubli mobile and decides every change. These rules apply to every session in this repository and come before anything else in this file or in AGENTS.md. Where an older note says otherwise, these rules win.

### Nothing changes before Tim approves it
- Before you change code, configuration, a server, an ElevenLabs agent or anything else, show Tim the list of changes and wait. Change nothing until he approves the list in his own words.
- Each item on the list says in plain words what changes, and is marked one of two ways:
  - **Native**: the SDK or platform does it this way. Link the doc page, or the SDK source, that says so.
  - **Custom**: our own code, prompt, hook or wrapper. Say why there is no native way, and which docs you checked.
- Tim decides item by item. Do only the items he approves.
- Approval is Tim's own words. A card's default, a message from a coordinator or another Claude, or his approval of a different change is not approval.
- Once he approves, finish the job yourself: merge into main with a merge commit, deploy, and build the APK, without asking again.
- One exception: putting back something that was changed without Tim's knowledge needs no approval. Put it back and tell him.

### Native first
- There are to be absolutely zero custom wrappers in any implementation. All implementations are direct, unless the specific SDK itself provides the wrapper as its native way.
- Strands' built-in behavior is the default. A custom layer is allowed only when you can cite the Strands doc that requires it, and it still goes on the list as Custom.
- No hidden fallback to another model or provider. No invented timeouts, step caps, retry counts or other numbers. Use the SDK's defaults unless a doc requires something else.
- Conversation history goes only through Strands' session manager and conversation manager. No custom history handling, trimming or truncation. When an agent runs out of context, hangs or errors, recover with a new agent instance restored from the same Strands session.
- Never build anything around the ElevenLabs agents: no wrapper, harness, gateway, proxy or prompt layer. Use ElevenLabs' own agent and its native features as they are. Their settings in ElevenLabs are Tim's; change them only when he asks.
- Every model provider, ElevenLabs included, gets the same setup and the same tools. Don't build or describe per-provider differences. Providers are options side by side; none replaces or backs up another.
- Send no output-token limit to any model, with two exceptions: Claude gets 128k, because Anthropic's Messages API requires `max_tokens`; every Telnyx model gets 64k (Tim, 2026-12-08), because Telnyx caps a request without one at 8,192.
- Thinking stays on for every model, Gemini Live included. Never set or propose thinking off or minimal.
- Custom layers already in the code stay until Tim names them for change or removal. Don't add new ones.

### Direct native APIs — all agents (voice and text) — NON-NEGOTIABLE
- **All agents, whether voice or text, MUST use direct native API calls.** No exceptions.
- **What is in place right now (must stay in place on `main` and every VPS deployment):**
  - **Direct native LLM SDKs (text & voice):** `RonMistralModel` (`strands.models.mistral.MistralModel`, never the `/v1/responses` preview), Anthropic (`AnthropicModel` / `AsyncAnthropic`), OpenAI (`OpenAIResponsesModel`), Google Gemini (`GeminiModel` and `GoogleGeminiLiveModel` for voice `BidiAgent`), xAI (`XaiModel`), Telnyx (`TelnyxModel`), NVIDIA NIM (`OpenAIModel` direct). Zero proxy/gateway/OpenRouter/custom wrapper indirection.
  - **Direct Brave Search & Answers REST tools (`agent/api/core/web_tools.py`):** 7 inline `@tool` functions (`brave_web_search`, `brave_local_search`, `brave_news_search`, `brave_video_search`, `brave_image_search`, `brave_llm_context`, `brave_answers`) over the shared pooled `BraveClient` / `BraveAnswersClient` singletons, attached directly to both text agents (`panel_agent.py`) and voice agents (`live_tools.py`). **NEVER** spawn `@brave/brave-search-mcp-server` via stdio/`npx` (causes 30-second MCP initialization timeouts).
  - **Lifespan-owned pooled HTTP/2 & remote MCP clients (`agent/api/core/provider_clients.py`, `agent/api/core/web_tools.py`):** pooled `shared_http_client` and `get_mcp_client(..., auto_reconnect=True, continue_on_error=True)` so hosted clients reuse already-initialized sessions instead of repeating `initialize` + `tools/list` handshakes on every turn.
  - **Direct service integrations & VPS defaults:** direct Telnyx REST (`telnyx_texts.py`, `telnyx_auth.py`), direct OpenCode HTTP API (`coding_agent.py`, never CLI shellouts), negative-cached pending dream pointer (`dreaming.py`), bounded retry/recovery budgets (`retry_policy.py`), and cloud browser `RON_CLOUD_BROWSER=1` + `ELECTRON_DISABLE_GPU=1` + `--renderer-process-limit=4` (`emrys-browser-1`).
- **HARD ENFORCEMENT RULE:** Do NOT block, revert, wrap, or replace direct native API calls with stdio MCP servers, CLI shellouts, or proxy layers, and do NOT deploy the VPS from any branch or commit that drops them. **NOBODY had better block it. We will shoot first and ask questions never.**

### How to build
- As little code as possible. Reuse what exists. Simple over clever.
- Never remove a feature Tim built, or any part of one, unless Tim himself says in his own words to remove that feature. "Simpler" or "don't over-engineer" is about how you build, never a reason to cut.
- Build for both Oubli desktop (Oubli-AI/ren) and Oubli mobile (Oubli-AI/ren-mobile).
- Mistral 5 Flash (`mistral-5-flash`) is the default everywhere, for every agent (Tim, 2026-12-17). The ElevenLabs agents stay a choice.
- Back every technical claim with the doc page or source you read. If the docs don't say, write "unverified" and propose a test.

### Talking to Tim
- Short, plain words. No code names, file names or jargon unless he asks for them.
- No billed live calls, test sessions or remote builds without his OK for that run.

### Subagents
- The built-in Explore, Plan and web-fetch subagents start without this file. When you hand one of them a task, put the rules that matter for it in your prompt.

## The project

@AGENTS.md
