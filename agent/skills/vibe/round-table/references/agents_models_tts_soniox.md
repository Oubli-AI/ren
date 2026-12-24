LiveKit docs › Build Agents › Models › TTS › Additional models › Soniox

---

# Soniox TTS plugin guide

> How to use the Soniox TTS plugin for LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [Soniox](https://soniox.com/) as a TTS provider for your voice agents.

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[soniox]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-soniox@1.x

```

### Authentication

The Soniox plugin requires an API key from the [Soniox console](https://console.soniox.com/).

Set `SONIOX_API_KEY` in your `.env` file.

### Usage

Use Soniox TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import soniox

session = AgentSession(
   tts=soniox.TTS(),
   # ... llm, stt, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   tts: new soniox.TTS(),
   // ... llm, stt, etc.
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference links in the [Additional resources](#additional-resources) section for a complete list of all available parameters.

- **`model`** _(string)_ (optional) - Default: `tts-rt-v1-preview`: Soniox TTS model to use. See [documentation](https://soniox.com/docs/tts/models) for a complete list of supported models.

- **`voice`** _(string)_ (optional) - Default: `Maya`: Voice to use for synthesis. For available options, see the [Soniox TTS voices list](https://soniox.com/docs/tts/concepts/voices).

- **`language`** _(string)_ (optional) - Default: `en`: Language code for the input text (such as "en", "es", "fr"). For supported values, see the [Soniox TTS languages list](https://soniox.com/docs/tts/concepts/languages).

- **`speed`** _(float)_ (optional) - Default: `1.0`: Speaking rate, where `1.0` is normal. Values below `1.0` slow speech down and above `1.0` speed it up. Valid range is `0.7` to `1.3`.

## Additional resources

The following resources provide more information about using Soniox with LiveKit Agents.

- **[Soniox docs](https://soniox.com/docs)**: Soniox's full docs site.

---

This document was rendered at 2026-12-24T14:31:42.491Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/soniox.md](https://docs.livekit.io/agents/models/tts/soniox.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).