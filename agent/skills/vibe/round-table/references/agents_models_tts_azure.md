LiveKit docs › Build Agents › Partner spotlight › Azure › Azure AI Speech TTS

---

# Azure Speech TTS plugin guide

> How to use the Azure Speech TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Azure Speech](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/overview) as a TTS provider for your voice agents.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[azure]~=1.8"

```

### Authentication

The Azure Speech plugin requires an [Azure Speech key](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-speech-to-text?tabs=macos,terminal&pivots=programming-language-python#prerequisites).

Set the following environment variables in your `.env` file:

```shell
AZURE_SPEECH_KEY=<azure-speech-key>
AZURE_SPEECH_REGION=<azure-speech-region>
AZURE_SPEECH_ENDPOINT=<azure-speech-endpoint>

```

### Usage

Use an Azure Speech TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.plugins import azure

session = AgentSession(
    tts=azure.TTS(
        speech_key="<speech_service_key>",
        speech_region="<speech_service_region>",
    ),
    # ... llm, stt, etc.
)

```

> ℹ️ **Authentication options**
> 
> To create an instance of `azure.TTS`, one of the following options must be met:
> 
> - `speech_endpoint` must be set, _or_
> - `speech_key` _and_ `speech_region` must both be set, _or_
> - `speech_auth_token` _and_ `speech_region` must both be set.
> 
> The [Azure Speech STT plugin](https://docs.livekit.io/agents/models/stt/azure.md) takes different authentication parameters than the TTS plugin. Check the page for each plugin for the options it supports.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/azure/index.html#livekit.plugins.azure.TTS) for a complete list of all available parameters.

- **`voice`** _(string)_ (optional): Voice for text-to-speech. To learn more, see [Select synthesis language and voice](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-speech-synthesis#select-synthesis-language-and-voice).

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/tts.md#language-codes) for the input text. To learn more, see [Select synthesis language and voice](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-speech-synthesis#select-synthesis-language-and-voice).

- **`sample_rate`** _(int)_ (optional) - Default: `24000`: Sample rate of the generated audio in Hz. Supported values are `8000`, `16000`, `22050`, `24000`, `44100`, and `48000`.

- **`prosody`** _(ProsodyConfig)_ (optional): Specify changes to pitch, rate, and volume for the speech output. To learn more, see [Adjust prosody](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice#adjust-prosody).

- **`style`** _(StyleConfig)_ (optional): Speaking style for the voice, with an optional `degree` between `0.1` and `2.0` that controls the intensity of the style. Only some voices support styles. To learn more, see [Speaking styles and roles](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice#use-speaking-styles-paralinguistics-and-roles).

- **`lexicon_uri`** _(string)_ (optional): URI of a custom pronunciation lexicon. To learn more, see [Use custom lexicon](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-pronunciation#custom-lexicon).

- **`speech_key`** _(string)_ (optional) - Environment: `AZURE_SPEECH_KEY`: Azure Speech key. To learn more, see [Azure Speech prerequisites](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-speech-to-text#prerequisites).

- **`speech_region`** _(string)_ (optional) - Environment: `AZURE_SPEECH_REGION`: Azure Speech region. To learn more, see [Azure Speech prerequisites](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-speech-to-text#prerequisites).

- **`speech_endpoint`** _(string)_ (optional) - Environment: `AZURE_SPEECH_ENDPOINT`: Azure Speech endpoint URL. When set, the plugin uses this endpoint instead of one built from `speech_region`.

- **`deployment_id`** _(string)_ (optional): Deployment ID of a custom neural voice.

- **`speech_auth_token`** _(string)_ (optional): Azure Speech authentication token. Use it together with `speech_region`.

## Metrics and usage labels

The Azure Speech TTS plugin builds the `model` value that appears in metrics and [session usage](https://docs.livekit.io/testing/observability/data.md#session-usage) from your configuration. The plugin reports `provider` as `Azure TTS`.

The `model` value uses the following format:

```text
{host or region}:{voice}
{host or region}:{voice}:{deployment_id}

```

The format follows these rules:

- The plugin uses the endpoint host if you configure `speech_endpoint`. Otherwise, it uses `speech_region`.
- The plugin extracts only the hostname from `speech_endpoint`, so the scheme and path aren't part of the value.
- The plugin appends `:{deployment_id}` if you configure `deployment_id`.
- The plugin reports `unknown` only if you configure neither `speech_endpoint` nor `speech_region`.

The following table shows example configurations and the resulting `model` value:

| Configuration | `model` value |
| --- | --- |
| `speech_region="eastus"`, default voice | `eastus:en-US-JennyNeural` |
| `speech_endpoint="https://eastus.tts.speech.microsoft.com/cognitiveservices/v1"`, default voice | `eastus.tts.speech.microsoft.com:en-US-JennyNeural` |
| `speech_endpoint="https://eastus.tts.speech.microsoft.com/cognitiveservices/v1"`, `deployment_id="cnv-123"` | `eastus.tts.speech.microsoft.com:en-US-JennyNeural:cnv-123` |

Earlier versions of the plugin always reported `unknown`, so a dashboard or cost report that groups by that value shows a new series for each combination of host or region, voice, and deployment. The Azure Speech STT plugin still reports `unknown` as its `model` value.

## Controlling speech and pronunciation

Azure Speech TTS supports Speech Synthesis Markup Language (SSML) for customizing generated speech. To learn more, see [SSML overview](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup).

## Additional resources

The following resources provide more information about using Azure Speech with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-azure/)**: The `livekit-plugins-azure` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/azure/index.html#livekit.plugins.azure.TTS)**: Reference for the Azure Speech TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-azure)**: View the source or contribute to the LiveKit Azure Speech TTS plugin.

- **[Azure Speech docs](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/overview)**: Azure Speech's full docs site.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Azure Speech.

- **[Azure ecosystem guide](https://docs.livekit.io/agents/integrations/azure.md)**: Overview of the entire Azure AI and LiveKit Agents integration.

---

This document was rendered at 2026-12-24T14:31:41.115Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/azure.md](https://docs.livekit.io/agents/models/tts/azure.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).