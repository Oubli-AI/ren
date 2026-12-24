> For clean Markdown of any page, append .md to the page URL.
> For a complete documentation index, see https://developers.deepgram.com/llms.txt.

# Flux TTS feature overview

This page summarizes what the Deepgram Flux TTS `/v2/speak` WebSocket supports. For the full wire protocol, see [Client messages](/docs/flux-tts/client-messages) and [Server messages](/docs/flux-tts/server-messages).

## Model Selection

| Feature      | Value                                            |
| ------------ | ------------------------------------------------ |
| Endpoint     | `/v2/speak` (WebSocket and REST)                 |
| Model format | `flux-{voice}-{language}` (e.g. `flux-haley-en`) |
| Model string | **Required** on every connection                 |

## Media Output Settings (streaming)

The streaming WebSocket emits **raw audio** (no container), so it supports raw PCM and G711 encodings only:

| Feature                          | Supported Values                                    |
| -------------------------------- | --------------------------------------------------- |
| `encoding`                       | `linear16` (default), `mulaw`, `alaw`               |
| `sample_rate` (`linear16`)       | `8000`, `16000`, `24000`, `32000`, `44100`, `48000` |
| `sample_rate` (`mulaw` / `alaw`) | `8000`, `16000`                                     |

> **Info**
>
> Compressed/containerized encodings (`opus`, `mp3`, `flac`, `aac`) and the `container` / `bit_rate` parameters are reserved for the batch REST transport (see [Transports](#transports)), not the streaming WebSocket. The streaming connection rejects unknown or batch-only parameters.

## Conversational surface

The streaming WebSocket only — the batch REST transport is a single request/response (see [Transports](#transports)).

| Feature            | Description                                                                                                 |
| ------------------ | ----------------------------------------------------------------------------------------------------------- |
| Turn lifecycle     | Server-assigned `speech_id`; `SpeechStarted` / `SpeechMetadata` events scoped to each turn                  |
| Streaming audio    | The server streams a turn's audio back as text comes in — no client-side chunking or flush placement needed |
| Manual flush       | `Flush` ends a turn: generates the remaining audio and emits `SpeechMetadata`                               |
| Cross-turn context | Prosody persists across turns for tonal consistency (no API surface)                                        |

## Transports

| Transport | Endpoint                                 | Use case                                                                                                                                                                                                           |
| --------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Streaming | `wss://api.deepgram.com/v2/speak`        | Live voice agents: low time-to-first-byte, turn-based synthesis                                                                                                                                                    |
| Batch     | `POST https://api.deepgram.com/v2/speak` | Pre-generating fixed audio (IVR prompts, notifications) where the whole text is known up front. Supports containerized/compressed encodings (`mp3` default, plus `opus`/`flac`/`aac` with `container`/`bit_rate`). |

## Session limits

| Limit                | Value  | Notes                                                                                                              |
| -------------------- | ------ | ------------------------------------------------------------------------------------------------------------------ |
| Max session duration | 1 hour | Server closes the WebSocket at the 1-hour mark.                                                                    |
| Inactivity timeout   | 60s    | Session closes after 60s with no inbound client message (`NET-0004`). A WebSocket Ping (or Pong) resets the timer. |

## Interruption & control

| Feature                 | Description                                                                                                                                                                                                                                              |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Interruption / barge-in | `Interrupt` cancels the active turn; `SpeechInterrupted` reports `text_spoken` / `text_remaining`. See [Interruption handling](/docs/flux-tts/interrupt-handling).                                                                                       |
| Mid-stream `Configure`  | Adjust `speed` (range depends on the model: `0.5`–`1.5` for English voices, `0.85`–`1.15` for other languages, in `0.05` steps) without reconnecting; applies at the next segment boundary.                                                              |
| `expressivity` (beta)   | Integer delivery-register dial, `-2` (calm) to `2` (animated), default `0`. Available on both transports. See [Expressivity](/docs/tts-expressivity).                                                                                                    |
| Inline controls         | Inline pronunciation (IPA, Early Access) on both transports; inline pause on batch only. Pronunciation cannot be combined with pause or with a `speed` other than `1.0`. See [Speed, pause, pronunciation](/docs/tts-voice-controls#combining-controls). |
| Markup stripping        | Recognized SSML / competitor tags are stripped with an `INPUT_MARKUP_STRIPPED` warning; synthesis continues. See [Markup handling](/docs/flux-tts/client-messages#markup-handling).                                                                      |

## Rate limits

> **Info**
>
> For information on Deepgram's concurrency rate limits, see the [API Rate Limits documentation](/reference/api-rate-limits).

---