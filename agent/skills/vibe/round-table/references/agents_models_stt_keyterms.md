LiveKit docs › Build Agents › Models › STT › Capabilities › Keyterm management

---

# Keyterm management

> Improve STT recognition of domain-specific vocabulary across providers, with optional automatic detection.

Available in:
- [x] Node.js
- [x] Python

## Overview

Keyterms improve recognition of distinctive words such as names, brands, products, places, and technical terms that the STT is most likely to misspell. In specialized domains, getting these few terms right often matters more than general transcription accuracy, and a wrong spelling can break a downstream response or tool call.

LiveKit Agents manages one keyterm set for the session and applies it to whichever STT you use, so you configure keyterms once instead of learning each provider's parameter. This works with models served through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and with STT plugins.

Supply keyterms as static terms you set ahead of time, as terms detected automatically from the live conversation, or both.

## Static keyterms

Pass a list of terms in `stt_context_options` (`keytermsOptions` in Node.js) on the `AgentSession`. These terms are applied for the entire session and are never removed by detection:

**Python**:

```python
from livekit.agents import AgentSession, STTContextOptions, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    stt_context_options=STTContextOptions(
        keyterms=["LiveKit", "Acme Corp"],
    ),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({ model: "assemblyai/assemblyai-stt-3-7-realtime-agent" }),
    keytermsOptions: {
        keyterms: ["LiveKit", "Acme Corp"],
    },
    // ... llm, tts, etc.
});

```

Keyterm state is owned by the session, so it survives agent handoffs within the same session.

## Automatic keyterm detection

When you don't know the vocabulary ahead of time, enable automatic detection. A background LLM reads the recent conversation transcript once per user turn (by default) and extracts distinctive spellings, such as a caller's name or a product mentioned during the call. The default detection model runs on [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), so no extra setup is required.

Detection is precision-focused. A wrong keyterm degrades recognition for the rest of the call with no recovery, so a term is applied only after the transcript corroborates it (for example, a spell-out the agent accepts, or the agent's own confident use of the term). Terms that aren't corroborated are tracked as candidates without affecting recognition, and dropped if they're never confirmed. When detection is uncertain, it changes nothing.

Enable automatic detection by setting `enabled` inside `keyterm_detection` (`keytermDetection` in Node.js):

**Python**:

```python
from livekit.agents import AgentSession, STTContextOptions, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    stt_context_options=STTContextOptions(
        keyterms=["LiveKit"],
        keyterm_detection={
            "enabled": True,
            "turn_interval": 1,
        },
    ),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({ model: "assemblyai/assemblyai-stt-3-7-realtime-agent" }),
    keytermsOptions: {
        keyterms: ["LiveKit"],
        keytermDetection: {
            enabled: true,
            turnInterval: 1,
        },
    },
    // ... llm, tts, etc.
});

```

Detection requires an STT that supports keyterms. If the STT doesn't, detection doesn't run, and LiveKit Agents logs a warning. See [Supported providers](#providers) for the current list.

### Detection options

Set these keys inside `keyterm_detection`. Node.js uses the camelCase equivalents (for example, `turn_interval` becomes `turnInterval`):

- **`enabled`** _(bool)_ (optional) - Default: `False`: Whether to run the background detector. Static keyterms still apply when detection is off.

- **`llm`** _(LLM | str | None)_ (optional) - Default: `None`: LLM used for extraction. When unset, a built-in detection model (`google/gemma-4-31b-it`) on LiveKit Inference is used. Pass an `LLM` instance or a model string to override. The agent's own LLM isn't used.

- **`turn_interval`** _(int)_ (optional) - Default: `1`: Run a detection pass once per this many user turns. Increase it to run detection less often and reduce LLM calls.

- **`max_keyterms`** _(int | None)_ (optional) - Default: `None`: Cap on the number of confirmed detected keyterms. When the number of confirmed terms exceeds the cap, detection drops the oldest first. Defaults to no cap.

- **`instructions`** _(str | None)_ (optional) - Default: `None`: Override the built-in extraction prompt.

- **`timeout`** _(float)_ (optional) - Default: `10.0`: Maximum time a single detection pass may run before it's dropped, making no change to the keyterms. Python takes seconds (default `10.0`). Node.js takes milliseconds (default `10000`). Raise it if a slow detection `llm` needs longer.

## Read and update keyterms

Read the effective keyterm set, static terms plus any confirmed detected terms, from the session:

**Python**:

```python
print(session.keyterms)

```

---

**Node.js**:

```typescript
console.log(session.keyterms);

```

Replace the static keyterms mid-session with `update_options` (`updateOptions` in Node.js). Auto-detected terms are left in place:

**Python**:

```python
session.update_options(keyterms=["LiveKit", "Acme Corp"])

```

---

**Node.js**:

```typescript
session.updateOptions({ keyterms: ["LiveKit", "Acme Corp"] });

```

## Supported providers

Keyterm management applies to any STT that supports keyterms. LiveKit Agents maps its managed keyterms into each provider's native parameter for you:

| Provider | Native parameter | Available through |
| --- | --- | --- |
| [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md) | `keyterm` | LiveKit Inference, plugin |
| [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md) | `keyterms_prompt` | LiveKit Inference, plugin |
| [Speechmatics](https://docs.livekit.io/agents/models/stt/speechmatics.md) | `additional_vocab` | LiveKit Inference |

Other keyterm-capable STT plugins also receive the managed set. For example, the Google plugin applies the terms as a recognition boost, when no custom `adaptation` is set. The [Fish Audio plugin](https://docs.livekit.io/agents/models/stt/fishaudio.md#keyterms) merges the managed terms with the terms in its `keyterms` parameter.

For STTs that don't support keyterms, LiveKit Agents ignores the managed terms and logs a warning.

To bypass the managed set on a keyterm-capable provider and pass its native parameter yourself, use `extra_kwargs` (`modelOptions` in Node.js). See the [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md) and [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md) pages for per-provider parameters.

## Additional resources

- **[STT models overview](https://docs.livekit.io/agents/models/stt.md)**: Browse all available STT models and providers.

- **[Deepgram STT](https://docs.livekit.io/agents/models/stt/deepgram.md)**: Model parameters and keyterm support for Deepgram.

- **[AssemblyAI STT](https://docs.livekit.io/agents/models/stt/assemblyai.md)**: Model parameters and keyterm support for AssemblyAI.

---

This document was rendered at 2026-12-24T14:31:40.235Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/keyterms.md](https://docs.livekit.io/agents/models/stt/keyterms.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).