
## OpenAI-compatible LLMs

## Overview

Many LLM providers expose an API that's compatible with OpenAI's format, which means LiveKit's OpenAI plugin can connect to them without a separate integration. For popular providers, the plugin includes convenience methods that pre-configure the endpoint for you. For any other compatible provider, you can pass a `base_url` directly.

These providers use the Chat Completions API format via `openai.LLM()`. If you're connecting directly to OpenAI's platform, use `openai.responses.LLM()` instead. To learn more, see [OpenAI API modes](https://docs.livekit.io/agents/models/llm/openai.md#api-modes) for details on the Responses API.

## Installation

Install the OpenAI plugin to use any of these providers:

**Python**:

```bash
uv add "livekit-agents[openai]~=1.8"

```

---

**Node.js**:

```bash
pnpm add @livekit/agents-plugin-openai@1.x

```

## Convenience methods

The OpenAI plugin includes wrapper methods for the following providers. Use these when available to handle endpoint configuration automatically:

| Provider | Python | Node.js |
| --- | --- | --- |
| [Azure](https://docs.livekit.io/agents/models/llm/azure-openai.md) | [`with_azure()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_azure) | [`withAzure()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withAzure) |
| CometAPI | [`with_cometapi()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_cometapi) |  |
| [DeepSeek](https://docs.livekit.io/agents/models/llm/deepseek.md) | [`with_deepseek()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_deepseek) | [`withDeepSeek()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withDeepSeek) |
| [Fireworks](https://docs.livekit.io/agents/models/llm/fireworks.md) | [`with_fireworks()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_fireworks) | [`withFireworks()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withFireworks) |
| [Groq](https://docs.livekit.io/agents/models/llm/groq.md) |  | [`withGroq()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withGroq) |
| [Letta](https://docs.livekit.io/agents/models/llm/letta.md) | [`with_letta()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_letta) |  |
| Meta |  | [`withMeta()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withMeta) |
| Nebius | [`with_nebius()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_nebius) |  |
| [OpenRouter](https://docs.livekit.io/agents/models/llm/openrouter.md) | [`with_openrouter()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_openrouter) |  |
| [OVHCloud](https://docs.livekit.io/agents/models/llm/ovhcloud.md) | [`with_ovhcloud()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_ovhcloud) | [`withOVHcloud()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withOVHcloud) |
| [Perplexity](https://docs.livekit.io/agents/models/llm/perplexity.md) | [`with_perplexity()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_perplexity) | [`withPerplexity()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withPerplexity) |
| Sambanova | [`with_sambanova()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_sambanova) |  |
| [Telnyx](https://docs.livekit.io/agents/models/llm/telnyx.md) | [`with_telnyx()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_telnyx) | [`withTelnyx()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withTelnyx) |
| [Together](https://docs.livekit.io/agents/models/llm/together.md) | [`with_together()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_together) | [`withTogether()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withTogether) |
| [VLM Run](https://docs.livekit.io/agents/models/llm/vlmrun.md) | [`with_vlmrun()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_vlmrun) |  |
| [SpaceXAI](https://docs.livekit.io/agents/models/llm/spacexai.md) | [`with_x_ai()`](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.LLM.with_x_ai) | [`withXAI()`](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.LLM.html#withXAI) |

## Using a custom endpoint

For providers that don't have a convenience method, but expose an OpenAI-compatible API, pass their endpoint and API key directly to the `openai.LLM` constructor:

**Python**:

```python
from livekit.plugins import openai

session = AgentSession(
    llm=openai.LLM(
        model="your-model-name",
        base_url="https://your-provider.com/v1",
        api_key="your-api-key",
    ),
    # ... tts, stt, vad, turn_detection, etc.
)

```

---

**Node.js**:

```typescript
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: new openai.LLM({
        model: 'your-model-name',
        baseURL: 'https://your-provider.com/v1',
        apiKey: 'your-api-key',
    }),
    // ... tts, stt, vad, turn_detection, etc.
});

```

---

#### STT

---

## Speech-to-text (STT) models overview

## Overview

STT models, also known as Automated Speech Recognition (ASR) models, are used for realtime transcription or translation of spoken audio. In voice AI, they form the first of three models in the core pipeline: text is transcribed by an STT model, then processed by an [LLM](https://docs.livekit.io/agents/models/llm.md) model to generate a response which is turned back into speech using a [TTS](https://docs.livekit.io/agents/models/tts.md) model.

You can choose a model served through LiveKit Inference, included with LiveKit Cloud. With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you prefer to manage billing and rate limits yourself, or need access to a provider not currently available through LiveKit Inference.

### LiveKit Inference

The following models are available in [LiveKit Inference](https://docs.livekit.io/agents/models.md#inference). Refer to the guide for each model for more details on additional configuration options.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

#### [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| STT 3.7 Realtime Agent | `assemblyai/assemblyai-stt-3-7-realtime-agent` | `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT`, `tr`, `nl`, `sv`, `no`, `da`, `fi`, `hi`, `vi`, `ar`, `he`, `ja`, `ur`, `zh`, `ru`, `ko`, `ca`, `gl`, `ro`, `et`, `fa`, `yue`, `af`, `mr`, `zu`, `xh`, `nn` | ✓ |
| Universal-3.6 Pro | `assemblyai/universal-3-6-pro` | `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT`, `tr`, `nl`, `sv`, `no`, `da`, `fi`, `hi`, `vi`, `ar`, `he`, `ja`, `ur`, `zh`, `ru`, `ko`, `ca`, `gl`, `ro`, `et`, `fa`, `yue`, `af`, `mr`, `zu`, `xh`, `nn` | ✓ |
| Universal-3.5 Pro | `assemblyai/universal-3-5-pro` **DEPRECATED** (retires February 1, 2027; use `assemblyai/assemblyai-stt-3-7-realtime-agent`) | `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT`, `tr`, `nl`, `sv`, `no`, `da`, `fi`, `hi`, `vi`, `ar`, `he`, `ja`, `ur`, `zh` | ✓ |
| Universal-Streaming | `assemblyai/universal-streaming` **DEPRECATED** (retires February 1, 2027; use `assemblyai/assemblyai-stt-3-7-realtime-agent`) | `en`, `en-US` | ✓ |
| Universal-Streaming-Multilingual | `assemblyai/universal-streaming-multilingual` **DEPRECATED** (retires February 1, 2027; use `assemblyai/assemblyai-stt-3-7-realtime-agent`) | `multi`, `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT` | ✓ |

#### [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Flux | `deepgram/flux-general-en` | `en` | ✓ |
| Flux (Multilingual) | `deepgram/flux-general-multi` | `multi`, `en`, `es`, `fr`, `de`, `hi`, `ru`, `pt`, `ja`, `it`, `nl` | ✓ |
| Nova-3 | `deepgram/nova-3` | `ar`, `ar-AE`, `ar-SA`, `ar-QA`, `ar-KW`, `ar-SY`, `ar-LB`, `ar-PS`, `ar-JO`, `ar-EG`, `ar-SD`, `ar-TD`, `ar-MA`, `ar-DZ`, `ar-TN`, `ar-IQ`, `ar-IR`, `be`, `bn`, `bs`, `bg`, `ca`, `hr`, `cs`, `da`, `da-DK`, `nl`, `nl-BE`, `en`, `en-US`, `en-AU`, `en-GB`, `en-IN`, `en-NZ`, `et`, `fi`, `fr`, `fr-CA`, `de`, `de-CH`, `el`, `he`, `hi`, `hu`, `id`, `it`, `ja`, `kn`, `ko`, `ko-KR`, `lv`, `lt`, `mk`, `ms`, `mr`, `no`, `fa`, `pl`, `pt`, `pt-BR`, `pt-PT`, `ro`, `ru`, `sr`, `sk`, `sl`, `es`, `es-419`, `sv`, `sv-SE`, `tl`, `ta`, `te`, `tr`, `uk`, `ur`, `vi`, `zh`, `zh-CN`, `zh-Hans`, `zh-TW`, `zh-Hant`, `zh-HK`, `multi` | ✓ |
| Nova-3 Medical | `deepgram/nova-3-medical` | `en`, `en-US`, `en-AU`, `en-CA`, `en-GB`, `en-IE`, `en-IN`, `en-NZ` | ✓ |
| Nova-3 Pharma | `deepgram/nova-3-pharma` | `en`, `en-US`, `en-AU`, `en-CA`, `en-GB`, `en-IE`, `en-IN`, `en-NZ` | ✓ |
| Nova-2 | `deepgram/nova-2` | `multi`, `bg`, `ca`, `zh`, `zh-CN`, `zh-Hans`, `zh-TW`, `zh-Hant`, `zh-HK`, `cs`, `da`, `da-DK`, `nl`, `nl-BE`, `en`, `en-US`, `en-AU`, `en-GB`, `en-NZ`, `en-IN`, `et`, `fi`, `fr`, `fr-CA`, `de`, `de-CH`, `el`, `hi`, `hu`, `id`, `it`, `ja`, `ko`, `ko-KR`, `lv`, `lt`, `ms`, `no`, `pl`, `pt`, `pt-BR`, `pt-PT`, `ro`, `ru`, `sk`, `es`, `es-419`, `sv`, `sv-SE`, `th`, `th-TH`, `tr`, `uk`, `vi` | ✓ |
| Nova-2 Conversational AI | `deepgram/nova-2-conversationalai` | `en`, `en-US` | ✓ |
| Nova-2 Medical | `deepgram/nova-2-medical` | `en`, `en-US` | ✓ |
| Nova-2 Phone Call | `deepgram/nova-2-phonecall` | `en`, `en-US` | ✓ |

#### [Cartesia](https://docs.livekit.io/agents/models/stt/cartesia.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Ink 2 | `cartesia/ink-2` | `en` | ✓ |
| Ink Whisper | `cartesia/ink-whisper` | `en`, `zh`, `de`, `es`, `ru`, `ko`, `fr`, `ja`, `pt`, `tr`, `pl`, `ca`, `nl`, `ar`, `sv`, `it`, `id`, `hi`, `fi`, `vi`, `he`, `uk`, `el`, `ms`, `cs`, `ro`, `da`, `hu`, `ta`, `no`, `th`, `ur`, `hr`, `bg`, `lt`, `la`, `mi`, `ml`, `cy`, `sk`, `te`, `fa`, `lv`, `bn`, `sr`, `az`, `sl`, `kn`, `et`, `mk`, `br`, `eu`, `is`, `hy`, `ne`, `mn`, `bs`, `kk`, `sq`, `sw`, `gl`, `mr`, `pa`, `si`, `km`, `sn`, `yo`, `so`, `af`, `oc`, `ka`, `be`, `tg`, `sd`, `gu`, `am`, `yi`, `lo`, `uz`, `fo`, `ht`, `ps`, `tk`, `nn`, `mt`, `sa`, `lb`, `my`, `bo`, `tl`, `mg`, `as`, `tt`, `haw`, `ln`, `ha`, `ba`, `jw`, `su`, `yue` |  |

#### [Fish Audio](https://docs.livekit.io/agents/models/stt/fishaudio.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Fish Audio Transcribe Stream 2 | `fishaudio/transcribe-stream-2` | `multi`, `ar`, `as`, `az`, `bn`, `bs`, `cs`, `da`, `de`, `el`, `en`, `es`, `fa`, `fr`, `gu`, `he`, `hi`, `hr`, `hy`, `id`, `it`, `ja`, `jv`, `kk`, `kn`, `ko`, `lv`, `ml`, `mr`, `ms`, `ne`, `nl`, `or`, `pa`, `pl`, `ps`, `pt`, `ro`, `ru`, `sk`, `sr`, `sw`, `ta`, `te`, `th`, `tl`, `tr`, `uk`, `ur`, `uz`, `vi`, `yue`, `zh` |  |

#### [Gemini](https://docs.livekit.io/agents/models/stt/gemini.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Gemini 3.5 Transcribe Live | `google/gemini-3.5-transcribe-live` | `en`, `es`, `fr`, `de`, `it`, `pt`, `nl`, `pl`, `tr`, `ru`, `ar`, `hi`, `ja`, `ko`, `zh`, `id`, `th`, `vi`, `sv`, `da`, `no`, `fi`, `cs`, `el`, `he`, `uk` | ✓ |
| Gemini Transcribe Live 1 | `google/gemini-transcribe-live-1` | `en`, `es`, `fr`, `de`, `it`, `pt`, `nl`, `pl`, `tr`, `ru`, `ar`, `hi`, `ja`, `ko`, `zh`, `id`, `th`, `vi`, `sv`, `da`, `no`, `fi`, `cs`, `el`, `he`, `uk` |  |

#### [Inworld](https://docs.livekit.io/agents/models/stt/inworld.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Inworld STT 1 | `inworld/inworld-stt-1` | `en`, `en-US` |  |

#### [Meta](https://docs.livekit.io/agents/models/stt/meta.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Muse Voice Transcribe 1.0 | `meta/muse-voice-transcribe-1.0` | `ar`, `bn`, `de`, `en`, `es`, `fr`, `he`, `hi`, `id`, `it`, `ja`, `kn`, `ko`, `mr`, `ms`, `nl`, `pl`, `pt`, `ta`, `te`, `th`, `tl`, `tr`, `vi`, `zh` |  |

#### [Microsoft AI](https://docs.livekit.io/agents/models/stt/microsoft-ai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| MAI-Transcribe-2 | `microsoft/mai-transcribe-2-streaming` | `multi`, `af`, `ar`, `az`, `bg`, `bs`, `ca`, `cs`, `da`, `de`, `el`, `en`, `es`, `et`, `fa`, `fi`, `fr`, `gl`, `he`, `hi`, `hu`, `hy`, `id`, `is`, `it`, `ja`, `kk`, `kn`, `ko`, `lt`, `lv`, `mk`, `mr`, `ms`, `ne`, `nl`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tr`, `uk`, `ur`, `vi`, `zh` |  |

#### [OpenAI](https://docs.livekit.io/agents/models/stt/openai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| GPT-Live Transcribe | `openai/gpt-live-transcribe` | `af`, `ar`, `az`, `be`, `bg`, `bs`, `ca`, `cs`, `cy`, `da`, `de`, `el`, `en`, `es`, `et`, `fa`, `fi`, `fr`, `gl`, `he`, `hi`, `hr`, `hu`, `hy`, `id`, `is`, `it`, `iw`, `ja`, `kk`, `kn`, `ko`, `lt`, `lv`, `mi`, `mk`, `mr`, `ms`, `ne`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sr`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `uk`, `ur`, `vi`, `zh`, `zh-cn`, `zh-tw`, `zh-hk`, `yue`, `cmn`, `fil`, `multi` | ✓ |

#### [Soniox](https://docs.livekit.io/agents/models/stt/soniox.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Soniox Real-Time STT v6 | `soniox/stt-rt-v6` | `multi`, `af`, `sq`, `ar`, `az`, `eu`, `be`, `bn`, `bs`, `bg`, `ca`, `zh`, `hr`, `cs`, `da`, `nl`, `en`, `et`, `fi`, `fr`, `gl`, `de`, `el`, `gu`, `he`, `hi`, `hu`, `is`, `id`, `it`, `ja`, `kn`, `kk`, `ko`, `lv`, `lt`, `mk`, `ms`, `ml`, `mr`, `no`, `fa`, `pl`, `pt`, `pa`, `ro`, `ru`, `sr`, `sk`, `sl`, `es`, `su`, `sw`, `sv`, `tl`, `ta`, `te`, `th`, `tr`, `uk`, `ur`, `uz`, `vi`, `cy` |  |

#### [Speechmatics](https://docs.livekit.io/agents/models/stt/speechmatics.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Speechmatics Linden-1 | `speechmatics/linden-1` | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Oak-1 | `speechmatics/oak-1` | `multi`, `ar`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cs`, `cy`, `da`, `de`, `el`, `en`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Enhanced | `speechmatics/enhanced` **RETIRED** (October 5, 2026; use `speechmatics/linden-1`) | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Standard | `speechmatics/standard` **RETIRED** (October 5, 2026; use `speechmatics/linden-1`) | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |

#### [SpaceXAI](https://docs.livekit.io/agents/models/stt/spacexai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Speech to Text | `xai/stt-1` | `en`, `ar`, `cs`, `da`, `nl`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `ms`, `fa`, `pl`, `pt`, `ro`, `ru`, `es`, `sv`, `th`, `tr`, `vi`, `fil`, `mk` | ✓ |
| Speech to Text 2 | `xai/stt-2` | `en`, `ar`, `cs`, `da`, `nl`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `ms`, `fa`, `pl`, `pt`, `ro`, `ru`, `es`, `sv`, `th`, `tr`, `vi`, `fil`, `mk` | ✓ |

> ⚠️ **Retired models**
> 
> Retired models are no longer accessible. If you're using a retired model, switch to a currently available model.

### Plugins

The LiveKit Agents framework also includes a variety of open source [plugins](https://docs.livekit.io/agents/models.md#plugins) for a wide range of STT providers. These plugins require authentication with the provider yourself, usually via an API key. You are responsible for setting up your own account and managing your own billing and credentials. The plugins are listed below, along with their availability for Python or Node.js.

| Provider | Python | Node.js |
| -------- | ------ | ------- |
| [Amazon Transcribe](https://docs.livekit.io/agents/models/stt/aws.md) | ✓ | — |
| [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md) | ✓ | ✓ |
| [Azure AI Speech](https://docs.livekit.io/agents/models/stt/azure.md) | ✓ | — |
| [Azure OpenAI](https://docs.livekit.io/agents/models/stt/azure-openai.md) | ✓ | — |
| [Baseten](https://docs.livekit.io/agents/models/stt/baseten.md) | ✓ | — |
| [Cartesia](https://docs.livekit.io/agents/models/stt/cartesia.md) | ✓ | — |
| [Clova](https://docs.livekit.io/agents/models/stt/clova.md) | ✓ | — |
| [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md) | ✓ | ✓ |
| [ElevenLabs](https://docs.livekit.io/agents/models/stt/elevenlabs.md) | ✓ | ✓ |
| [fal](https://docs.livekit.io/agents/models/stt/fal.md) | ✓ | — |
| [Fish Audio](https://docs.livekit.io/agents/models/stt/fishaudio.md) | ✓ | — |
| [Gemini](https://docs.livekit.io/agents/models/stt/gemini.md) | ✓ | ✓ |
| [Gladia](https://docs.livekit.io/agents/models/stt/gladia.md) | ✓ | — |
| [Gnani](https://docs.livekit.io/agents/models/stt/gnani.md) | ✓ | — |
| [Google Cloud](https://docs.livekit.io/agents/models/stt/google.md) | ✓ | — |
| [Gradium](https://docs.livekit.io/agents/models/stt/gradium.md) | ✓ | — |
| [Groq](https://docs.livekit.io/agents/models/stt/groq.md) | ✓ | — |
| [Inworld](https://docs.livekit.io/agents/models/stt/inworld.md) | ✓ | ✓ |
| [Lokutor](https://docs.livekit.io/agents/models/stt/lokutor.md) | ✓ | — |
| [Meta](https://docs.livekit.io/agents/models/stt/meta.md) | ✓ | ✓ |
| [Microsoft AI](https://docs.livekit.io/agents/models/stt/microsoft-ai.md) | ✓ | ✓ |
| [Mistral AI](https://docs.livekit.io/agents/models/stt/mistralai.md) | ✓ | ✓ |
| [Nabrah](https://docs.livekit.io/agents/models/stt/nabrah.md) | ✓ | — |
| [Nvidia](https://docs.livekit.io/agents/models/stt/nvidia.md) | ✓ | — |
| [OpenAI](https://docs.livekit.io/agents/models/stt/openai.md) | ✓ | ✓ |
| [OVHCloud](https://docs.livekit.io/agents/models/stt/ovhcloud.md) | ✓ | ✓ |
| [Reson8](https://docs.livekit.io/agents/models/stt/reson8.md) | ✓ | — |
| [Sarvam](https://docs.livekit.io/agents/models/stt/sarvam.md) | ✓ | ✓ |
| [Simplismart](https://docs.livekit.io/agents/models/stt/simplismart.md) | ✓ | — |
| [Smallest AI](https://docs.livekit.io/agents/models/stt/smallestai.md) | ✓ | — |
| [Soniox](https://docs.livekit.io/agents/models/stt/soniox.md) | ✓ | ✓ |
| [SpaceXAI](https://docs.livekit.io/agents/models/stt/spacexai.md) | ✓ | ✓ |
| [Speechmatics](https://docs.livekit.io/agents/models/stt/speechmatics.md) | ✓ | — |
| [Spitch](https://docs.livekit.io/agents/models/stt/spitch.md) | ✓ | — |
| [Zoom](https://docs.livekit.io/agents/models/stt/zoom.md) | ✓ | — |
| [SLNG (deprecated)](https://docs.livekit.io/agents/models/stt/slng.md) | ✓ | — |

Have another provider in mind? LiveKit is open source and welcomes [new plugin contributions](https://docs.livekit.io/agents/models/contributing.md).

## Usage

To set up STT in an `AgentSession`, use the `STT` class from the `inference` module. Consult the [models list](#inference) for available models and languages.

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({ model: "assemblyai/assemblyai-stt-3-7-realtime-agent" }),
    // ... llm, tts, etc.
})

```

### Multilingual transcription

Some models detect the spoken language and switch between languages mid-conversation, so you don't need to know the language of the input audio in advance. AssemblyAI STT 3.7 Realtime Agent, Universal-3.5 Pro, and Universal-Streaming Multilingual do this when you leave `language` unset, as in the preceding example. To transcribe one known language instead, set `language` to its [language code](#language-codes). See [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md) for the languages it supports.

[Soniox STT v6](https://docs.livekit.io/agents/models/stt/soniox.md#inference) detects the spoken language when you omit `language` or set it to `multi`. To guide recognition, pass a list of expected languages in `language_hints`.

Deepgram models that support `multi`, such as Nova-3, also detect and switch languages when you set the language to `multi`. The languages `multi` covers vary by model. See [multilingual transcription](https://docs.livekit.io/agents/models/stt/deepgram.md#multilingual).

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    stt="deepgram/nova-3:multi",
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "deepgram/nova-3:multi",
    // ... llm, tts, etc.
})

```

### Additional parameters

More configuration options, such as custom vocabulary, are available for each model. To set additional parameters, use the `STT` class from the `inference` module. Consult each model reference for examples and available parameters.

## Advanced features

The following sections cover more advanced topics common to all STT providers. For more detailed reference on individual provider configuration, consult the model reference or plugin documentation for that provider.

### Automatic model selection

If you don't need to use any specific model features, and are only interested in the best model available for a given language, you can specify the language alone with the special model ID `auto`. LiveKit Inference chooses the best model for the given language automatically.

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    # Use the best available model for Spanish
    stt="auto:es",   
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    // Use the best available model for Spanish
    stt: "auto:es",
})

```

LiveKit Inference supports the following languages. You can pass any of these values using the [`LanguageCode`](#language-codes) type, which accepts ISO 639-1, BCP-47, ISO 639-3, language names, and other common formats.

- `en`: English
- `en-AU`: English (Australia)
- `en-CA`: English (Canada)
- `en-GB`: English (United Kingdom)
- `en-IE`: English (Ireland)
- `en-IN`: English (India)
- `en-NZ`: English (New Zealand)
- `en-US`: English (United States)
- `af`: Afrikaans
- `afr`: afr
- `am`: Amharic
- `amh`: amh
- `ar`: Arabic
- `ar_en`: ar_en
- `ar-AE`: Arabic (United Arab Emirates)
- `ar-DZ`: Arabic (Algeria)
- `ar-EG`: Arabic (Egypt)
- `ar-IQ`: Arabic (Iraq)
- `ar-IR`: Arabic (Iran)
- `ar-JO`: Arabic (Jordan)
- `ar-KW`: Arabic (Kuwait)
- `ar-LB`: Arabic (Lebanon)
- `ar-MA`: Arabic (Morocco)
- `ar-PS`: Arabic (Palestine)
- `ar-QA`: Arabic (Qatar)
- `ar-SA`: Arabic (Saudi Arabia)
- `ar-SD`: Arabic (Sudan)
- `ar-SY`: Arabic (Syria)
- `ar-TD`: Arabic (Chad)
- `ar-TN`: Arabic (Tunisia)
- `ara`: ara
- `as`: Assamese
- `asm`: asm
- `ast`: ast
- `az`: Azerbaijani
- `azj`: azj
- `ba`: Bashkir
- `be`: Belarusian
- `bel`: bel
- `ben`: ben
- `bg`: Bulgarian
- `bn`: Bengali
- `bo`: Tibetan
- `bos`: bos
- `br`: Breton
- `bs`: Bosnian
- `bul`: bul
- `ca`: Catalan
- `cat`: cat
- `ceb`: ceb
- `ces`: ces
- `cmn`: cmn
- `cmn_en`: cmn_en
- `cmn_en_ms_ta`: cmn_en_ms_ta
- `cs`: Czech
- `cy`: Welsh
- `cym`: cym
- `da`: Danish
- `da-DK`: Danish (Denmark)
- `dan`: dan
- `de`: German
- `de-AT`: German (Austria)
- `de-CH`: German (Switzerland)
- `de-DE`: German (Germany)
- `deu`: deu
- `el`: Greek
- `ell`: ell
- `en_ms`: en_ms
- `en_ta`: en_ta
- `eng`: eng
- `eo`: eo
- `es`: Spanish
- `es-419`: Spanish (Latin America)
- `es-AR`: Spanish (Argentina)
- `es-BO`: Spanish (Bolivia)
- `es-CL`: Spanish (Chile)
- `es-CO`: Spanish (Colombia)
- `es-CR`: Spanish (Costa Rica)
- `es-CU`: Spanish (Cuba)
- `es-DO`: Spanish (Dominican Republic)
- `es-EC`: Spanish (Ecuador)
- `es-ES`: Spanish (Spain)
- `es-GT`: Spanish (Guatemala)
- `es-HN`: Spanish (Honduras)
- `es-MX`: Spanish (Mexico)
- `es-NI`: Spanish (Nicaragua)
- `es-PA`: Spanish (Panama)
- `es-PE`: Spanish (Peru)
- `es-PR`: Spanish (Puerto Rico)
- `es-PY`: Spanish (Paraguay)
- `es-SV`: Spanish (El Salvador)
- `es-UY`: Spanish (Uruguay)
- `es-VE`: Spanish (Venezuela)
- `est`: est
- `et`: Estonian
- `eu`: Basque
- `fa`: Farsi
- `fas`: fas
- `ff`: ff
- `fi`: Finnish
- `fil`: Filipino
- `fin`: fin
- `fo`: Faroese
- `fr`: French
- `fr-BE`: French (Belgium)
- `fr-CA`: French (Canada)
- `fr-CH`: French (Switzerland)
- `fr-FR`: French (France)
- `fra`: fra
- `ful`: ful
- `ga`: Irish
- `gl`: Galician
- `gle`: gle
- `glg`: glg
- `gu`: Gujarati
- `guj`: guj
- `ha`: Hausa
- `hau`: hau
- `haw`: Hawaiian
- `he`: Hebrew
- `heb`: heb
- `hi`: Hindi
- `hin`: hin
- `hr`: Croatian
- `hrv`: hrv
- `ht`: Haitian
- `hu`: Hungarian
- `hun`: hun
- `hy`: Armenian
- `hye`: hye
- `ia`: ia
- `ibo`: ibo
- `id`: Indonesian
- `ig`: ig
- `ind`: ind
- `is`: Icelandic
- `isl`: isl
- `it`: Italian
- `it-CH`: Italian (Switzerland)
- `it-IT`: Italian (Italy)
- `ita`: ita
- `iw`: iw
- `ja`: Japanese
- `jav`: jav
- `jpn`: jpn
- `jv`: jv
- `jw`: Javanese
- `ka`: Georgian
- `kan`: kan
- `kat`: kat
- `kaz`: kaz
- `kea`: kea
- `khm`: khm
- `kir`: kir
- `kk`: Kazakh
- `km`: Khmer
- `kn`: Kannada
- `ko`: Korean
- `ko-KR`: Korean (South Korea)
- `kor`: kor
- `ku`: ku
- `kur`: kur
- `ky`: ky
- `la`: Latin
- `lao`: lao
- `lav`: lav
- `lb`: Luxembourgish
- `lg`: lg
- `lin`: lin
- `lit`: lit
- `ln`: Lingala
- `lo`: Lao
- `lt`: Lithuanian
- `ltz`: ltz
- `lug`: lug
- `luo`: luo
- `lv`: Latvian
- `mal`: mal
- `mar`: mar
- `mg`: Malagasy
- `mi`: Maori
- `mk`: Macedonian
- `mkd`: mkd
- `ml`: Malayalam
- `mlt`: mlt
- `mn`: Mongolian
- `mon`: mon
- `mr`: Marathi
- `mri`: mri
- `ms`: Malay
- `msa`: msa
- `mt`: Maltese
- `multi`: multilingual (automatic)
- `my`: Myanmar
- `mya`: mya
- `ne`: Nepali
- `nep`: nep
- `nl`: Dutch
- `nl-BE`: Dutch (Belgium)
- `nld`: nld
- `nn`: Norwegian Nynorsk
- `no`: Norwegian
- `nor`: nor
- `nso`: nso
- `ny`: ny
- `nya`: nya
- `oc`: Occitan
- `oci`: oci
- `or`: or
- `ori`: ori
- `pa`: Punjabi
- `pan`: pan
- `pl`: Polish
- `pol`: pol
- `por`: por
- `ps`: Pashto
- `pt`: Portuguese
- `pt-BR`: Portuguese (Brazil)
- `pt-PT`: Portuguese (Portugal)
- `pus`: pus
- `ro`: Romanian
- `ron`: ron
- `ru`: Russian
- `rus`: rus
- `sa`: Sanskrit
- `sd`: Sindhi
- `si`: Sinhala
- `sk`: Slovak
- `sl`: Slovenian
- `slk`: slk
- `slv`: slv
- `sn`: Shona
- `sna`: sna
- `snd`: snd
- `so`: Somali
- `som`: som
- `spa`: spa
- `sq`: Albanian
- `sr`: Serbian
- `srp`: srp
- `su`: Sundanese
- `sv`: Swedish
- `sv-SE`: Swedish (Sweden)
- `sw`: Swahili
- `swa`: swa
- `swe`: swe
- `ta`: Tamil
- `tam`: tam
- `te`: Telugu
- `tel`: tel
- `tg`: Tajik
- `tgk`: tgk
- `th`: Thai
- `th-TH`: Thai (Thailand)
- `tha`: tha
- `tk`: Turkmen
- `tl`: Tagalog
- `tr`: Turkish
- `tt`: Tatar
- `tur`: tur
- `ug`: ug
- `uk`: Ukrainian
- `ukr`: ukr
- `umb`: umb
- `ur`: Urdu
- `urd`: urd
- `uz`: Uzbek
- `uzb`: uzb
- `vi`: Vietnamese
- `vie`: vie
- `wo`: wo
- `wol`: wol
- `xh`: xh
- `xho`: xho
- `yi`: Yiddish
- `yo`: Yoruba
- `yue`: Cantonese
- `zh`: Chinese
- `zh-cn`: zh-cn
- `zh-CN`: Simplified Chinese (China)
- `zh-Hans`: Simplified Chinese
- `zh-Hant`: Traditional Chinese
- `zh-hk`: zh-hk
- `zh-HK`: Traditional Chinese (Hong Kong)
- `zh-tw`: zh-tw
- `zh-TW`: Traditional Chinese (Taiwan)
- `zho`: zho
- `zu`: zu
- `zul`: zul

### Keyterms

Improve recognition of domain-specific vocabulary, such as names, brands, and technical terms, with a single keyterm set that applies across providers. You can supply static keyterms and enable automatic detection from the live conversation. For details, see [Keyterm management](https://docs.livekit.io/agents/models/stt/keyterms.md).

### Custom STT

To create an entirely custom STT, implement the [STT node](https://docs.livekit.io/agents/build/nodes.md#stt_node) in your agent.

### Standalone usage

You can use an `STT` instance in a standalone fashion, without an `AgentSession`, using the streaming interface. Use `push_frame` to add [realtime audio frames](https://docs.livekit.io/transport/media.md) to the stream, and then consume a stream of `SpeechEvent` events as output.

Here is an example of a standalone STT app:

** Filename: `agent.py`**

```python
import asyncio

from dotenv import load_dotenv

from livekit import agents, rtc
from livekit.agents import AgentServer
from livekit.agents.stt import SpeechEventType, SpeechEvent
from typing import AsyncIterable
from livekit.plugins import (
    deepgram,
)

load_dotenv(".env.local")

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    @ctx.room.on("track_subscribed")
    def on_track_subscribed(track: rtc.RemoteTrack):
        print(f"Subscribed to track: {track.name}")

        asyncio.create_task(process_track(track))

    async def process_track(track: rtc.RemoteTrack):
        stt = deepgram.STT(model="nova-2")
        stt_stream = stt.stream()
        audio_stream = rtc.AudioStream(track)

        async with asyncio.TaskGroup() as tg:
            # Create task for processing STT stream
            stt_task = tg.create_task(process_stt_stream(stt_stream))

            # Process audio stream
            async for audio_event in audio_stream:
                stt_stream.push_frame(audio_event.frame)

            # Indicates the end of the audio stream
            stt_stream.end_input()

            # Wait for STT processing to complete
            await stt_task

    async def process_stt_stream(stream: AsyncIterable[SpeechEvent]):
        try:
            async for event in stream:
                if event.type == SpeechEventType.FINAL_TRANSCRIPT:
                    print(f"Final transcript: {event.alternatives[0].text}")
                elif event.type == SpeechEventType.INTERIM_TRANSCRIPT:
                    print(f"Interim transcript: {event.alternatives[0].text}")
                elif event.type == SpeechEventType.START_OF_SPEECH:
                    print("Start of speech")
                elif event.type == SpeechEventType.END_OF_SPEECH:
                    print("End of speech")
        finally:
            await stream.aclose()


if __name__ == "__main__":
    agents.cli.run_app(server)


```

### VAD and StreamAdapter

Some STT providers or models, such as [Whisper](https://github.com/openai/whisper), don't support streaming input. In these cases, your app must determine when a chunk of audio represents a complete segment of speech. You can do this using VAD together with the `StreamAdapter` class.

The following example modifies the previous example to use VAD and `StreamAdapter` to buffer user speech until VAD detects the end of speech:

```python
from livekit import agents, rtc
from livekit.agents import inference
from livekit.plugins import openai

async def process_track(ctx: agents.JobContext, track: rtc.Track):
  whisper_stt = openai.STT()
  vad = inference.VAD(
    model="silero",
    min_speech_duration=0.1,
    min_silence_duration=0.5,
  )
  # StreamAdapter buffers audio until VAD emits an END_OF_SPEECH event
  stt = agents.stt.StreamAdapter(stt=whisper_stt, vad=vad)
  stt_stream = stt.stream()
  ...

```

### Speaker diarization

Speaker diarization identifies which speaker is talking when several people share one microphone. STT providers that support diarization label each transcript with a speaker identifier. In Python, you can wrap the STT with `MultiSpeakerAdapter` to detect the primary speaker and suppress or label background speech. To learn more, including the full list of supported providers, see [Speaker diarization](https://docs.livekit.io/agents/models/stt/diarization.md).

### Provider-specific metadata

When you use LiveKit Inference, some STT providers include additional information with each transcript. This information is available in the `metadata` field of each `SpeechData` object in the `alternatives` list (`event.alternatives[0].metadata`). If a provider doesn't include any additional information, the field is `None` (Python) or `undefined` (Node.js).

The following providers populate `metadata` today:

| Provider | Metadata field | Contents |
| --- | --- | --- |
| [Inworld](https://docs.livekit.io/agents/models/stt/inworld.md#voice-profile) | `metadata["voice_profile"]` | Detected attributes such as age, emotion, pitch, vocal style, accent, and gender. |
| [SpaceXAI](https://docs.livekit.io/agents/models/stt/spacexai.md#metadata) | `metadata["speech_final"]` | Whether the provider has detected the end of the current utterance. |

Any Inference provider that emits per-transcript data populates `metadata`.

To read it, access `metadata` on a transcript alternative. The following example overrides the [STT node](https://docs.livekit.io/agents/build/nodes.md#stt_node) to inspect the metadata on each final transcript. Interim transcripts can also carry metadata, so filter on the event type you need:

**Python**:

```python
from typing import AsyncIterable

from livekit import rtc
from livekit.agents import Agent, ModelSettings, stt


class MyAgent(Agent):
    async def stt_node(
        self, audio: AsyncIterable[rtc.AudioFrame], model_settings: ModelSettings
    ) -> AsyncIterable[stt.SpeechEvent]:
        async for event in Agent.default.stt_node(self, audio, model_settings):
            if event.type == stt.SpeechEventType.FINAL_TRANSCRIPT:
                alt = event.alternatives[0]
                # metadata is None unless the provider emits extra data
                if alt.metadata:
                    voice_profile = alt.metadata.get("voice_profile")
                    print(f"voice profile: {voice_profile}")
            yield event

```

---

**Node.js**:

```typescript
import { stt, voice } from '@livekit/agents';
import type { AudioFrame } from '@livekit/rtc-node';
import { ReadableStream, TransformStream } from 'stream/web';

const agent = voice.Agent.create({
  async sttNode(ctx, audio, modelSettings) {
    const events = await voice.Agent.default.sttNode(ctx.agent, audio, modelSettings);
    if (!events) return null;

    return events.pipeThrough(
      new TransformStream({
        transform(event, controller) {
          if (typeof event !== 'string' && event.type === stt.SpeechEventType.FINAL_TRANSCRIPT) {
            // metadata is typed as Record<string, unknown>, so narrow before use
            const voiceProfile = event.alternatives?.[0]?.metadata?.['voice_profile'];
            if (voiceProfile && typeof voiceProfile === 'object') {
              console.log('voice profile:', voiceProfile);
            }
          }
          controller.enqueue(event);
        },
      }),
    );
  },
});

```

### Language codes

All STT plugins and LiveKit Inference use the `LanguageCode` type for the `language` parameter. `LanguageCode` accepts any common language format and normalizes it automatically to [BCP-47](https://www.rfc-editor.org/info/bcp47). You don't need to look up the specific format each provider expects. Pass any of the following and the framework handles the conversion:

- ISO 639-1: `"en"`, `"es"`, `"fr"`
- BCP-47 with region: `"en-US"`, `"zh-Hans-CN"`
- ISO 639-3: `"eng"`, `"spa"`
- Language names: `"english"`, `"spanish"`
- Underscored variants: `"en_us"` (normalized to `"en-US"`)

For example, all of the following are equivalent:

**Python**:

```python
from livekit.agents import LanguageCode

LanguageCode("english")  # → "en"
LanguageCode("eng")      # → "en"
LanguageCode("en")       # → "en"
LanguageCode("en-US")    # → "en-US"
LanguageCode("en_us")    # → "en-US"

```

`LanguageCode` is a `str` subclass, so you can use it anywhere a string is expected. It also provides properties for extracting parts of the code:

- `.language`: Base ISO 639-1 code (for example, `"en"` from `"en-US"`).
- `.region`: Region subtag, if present (for example, `"US"` from `"en-US"`).
- `.iso`: ISO 639-1 tag with region (for example, `"zh-CN"` from `"cmn-Hans-CN"`).

---

**Node.js**:

```typescript
import { normalizeLanguage } from '@livekit/agents';

normalizeLanguage("english")  // → "en"
normalizeLanguage("eng")      // → "en"
normalizeLanguage("en")       // → "en"
normalizeLanguage("en-US")    // → "en-US"
normalizeLanguage("en_us")    // → "en-US"

```

In Node.js, `LanguageCode` is a branded `string` type. Use `normalizeLanguage()` to convert a plain string to a `LanguageCode`, and the standalone helper functions to extract parts of the code:

- `getBaseLanguage(lang)`: Base ISO 639-1 code (for example, `"en"` from `"en-US"`).
- `getLanguageRegion(lang)`: Region subtag, if present (for example, `"US"` from `"en-US"`).
- `getIsoLanguage(lang)`: ISO 639-1 tag with region (for example, `"zh-CN"` from `"cmn-Hans-CN"`).

## Additional resources

The following resources cover related topics that might be useful for your app.

- **[Text and transcriptions](https://docs.livekit.io/agents/build/text.md)**: Integrate realtime text features into your agent.

- **[Pipeline nodes](https://docs.livekit.io/agents/build/nodes.md)**: Learn how to customize the behavior of your agent by overriding nodes in the voice pipeline.

- **[Inference pricing](https://livekit.com/pricing/inference#stt)**: The latest pricing information for STT models in LiveKit Inference.
