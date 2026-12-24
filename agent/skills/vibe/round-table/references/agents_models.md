LiveKit docs › Build Agents › Models › Overview

---

# Models overview

> Choose the right AI models for your voice agent.

## Overview

Voice agents require one or more AI models to provide understanding, intelligence, and speech. You can choose to use a high-performance STT-LLM-TTS voice pipeline constructed from multiple specialized models, or to use a realtime model with direct speech-to-speech capabilities. For a comparison of these pipeline types and guidance on when to use each one, see [Pipeline types](https://docs.livekit.io/agents/models/pipelines.md).

LiveKit Agents includes support for a wide variety of AI providers, from the largest research companies to emerging startups. You can use LiveKit Inference to access many of these models [directly through LiveKit Cloud](#inference), or you can use the open source [plugins](#plugins) to connect directly to a wider range of model providers.

## LiveKit Inference

LiveKit Inference provides access to many of the best models and providers for voice agents, including STT, LLM, TTS, and realtime models from OpenAI, Google, AssemblyAI, Deepgram, Cartesia, Inworld, and more. LiveKit Inference is included with LiveKit Cloud and doesn't require additional plugins. It's [zero data retention](https://docs.livekit.io/agents/models/inference.md#zero-data-retention) by default, so your prompts, audio, and model outputs are never stored or used to train models.

- **[LiveKit Inference](https://docs.livekit.io/agents/models/inference.md)**: Access STT, LLM, TTS, and realtime models.

## Plugins

LiveKit Agents includes a large ecosystem of open source plugins for a variety of AI providers. Each plugin is designed to support a single provider, but may cover a range of functionality depending on the provider. For instance, the OpenAI plugin includes support for OpenAI language models, speech, transcription, and the GPT-Live and Realtime API speech-to-speech models.

For Python, the plugins are offered as optional dependencies on the base SDK. For instance, to install the SDK with the OpenAI plugin, run the following command:

```shell
uv add "livekit-agents[openai]~=1.8"

```

For Node.js, the plugins are offered as individual packages. For instance, to install the OpenAI plugin, use the following command:

```shell
pnpm add "@livekit/agents-plugin-openai@1.x"

```

Each plugin requires that you have your own account with the provider, as well as an API key or other credentials. You can find authentication instructions in the documentation for each individual plugin.

### OpenAI API compatibility

Many providers have standardized around the OpenAI API format for chat completions and more. Support for a number of these providers is included out-of-the-box with the OpenAI plugin, and you can find specific instructions in the associated documentation. For any provider not included, you can override the API key and base URL at initialization for the LLM, STT, and TTS interfaces in the plugin.

> ❗ **API Mode for OpenAI-Compatible Endpoints**
> 
> When using OpenAI-compatible endpoints (providers with custom `base_url`), confirm you're using the API mode that matches the implementation, as mode choice varies by provider. See [API modes](https://docs.livekit.io/agents/models/llm/openai.md#api-modes) for more information.

**Python**:

```python
from livekit.plugins import openai
import os

session = AgentSession(
   llm=openai.LLM(
      model="model-name", 
      base_url="https://api.provider.com/v1", 
      api_key=os.getenv("PROVIDER_API_KEY")
   ),
    # ... stt, tts, etc ...
)

```

---

**Node.js**:

```typescript
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: openai.LLM({ 
      model: "model-name", 
      baseURL: "https://api.provider.com/v1", 
      apiKey: process.env.PROVIDER_API_KEY
   }),
   // ... stt, tts, etc ...
});

```

### Contributing

The LiveKit Agents plugin framework is extensible and community-driven. To build a plugin for a new provider, or to tell LiveKit about an upcoming model launch, see [Contributing plugins](https://docs.livekit.io/agents/models/contributing.md).

## Usage

Use models with the `AgentSession` class. This class accepts models in the `stt`, `tts`, and `llm` arguments. For LiveKit Inference models, use the `inference` module classes. For plugin models, use the plugin classes directly.

For instance, a simple `AgentSession` built on LiveKit Inference might look like the following:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/flux-general",
        language="en"
    ),
    llm=inference.LLM(
        model="google/gemma-4-31b-it",
    ),
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "deepgram/flux-general",
        language: "en"
    }),
    llm: new inference.LLM({
        model: "google/gemma-4-31b-it",
    }),
    tts: "fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
});

```

To use plugins instead, you can configure it like this:

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import openai, cartesia, assemblyai

# Use Responses API (recommended for direct OpenAI usage)
session = AgentSession(
    llm=openai.responses.LLM(model="gpt-5.3-chat-latest"),
    tts=cartesia.TTS(model="sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"),
    stt=assemblyai.STT(language="en"),
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';
import * as cartesia from '@livekit/agents-plugin-cartesia';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new AgentSession({
    llm: new openai.responses.LLM({ model: "gpt-5.3-chat-latest" }),
    tts: new cartesia.TTS({ model: "sonic-3", voice: "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc" }),
    stt: new assemblyai.STT({ language: "en" }),
});

```

You can use a combination of LiveKit Inference and plugins to build your voice agent. Additionally, you can change models during a session to optimize for different use cases or conversation phases. For more information, see [Workflows](https://docs.livekit.io/agents/logic/workflows.md).

## In this section

The following guides cover all models available in LiveKit Agents, both through LiveKit Inference and additional plugins. Refer to these guides for model availability, configuration options, and usage instructions.

- **[LiveKit Inference](https://docs.livekit.io/agents/models/inference.md)**: Access STT, LLM, TTS, and realtime models.

- **[Large language models (LLM)](https://docs.livekit.io/agents/models/llm.md)**: Chat and reasoning models from the largest research companies and emerging startups.

- **[Speech-to-text (STT)](https://docs.livekit.io/agents/models/stt.md)**: Transcription models from providers including Deepgram and AssemblyAI.

- **[Text-to-speech (TTS)](https://docs.livekit.io/agents/models/tts.md)**: Speech models and custom voices from providers including Cartesia and Fish Audio.

- **[Realtime models](https://docs.livekit.io/agents/models/realtime.md)**: Speech-to-speech models from providers including OpenAI and Google.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Models that answer questions about a conversation instead of generating text.

- **[Virtual avatars](https://docs.livekit.io/agents/models/avatar.md)**: Realtime video avatars from providers including Anam and Tavus.

---

This document was rendered at 2026-12-24T14:31:36.389Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models.md](https://docs.livekit.io/agents/models.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).