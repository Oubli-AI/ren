> For clean Markdown of any page, append .md to the page URL.
> For a complete documentation index, see https://developers.deepgram.com/llms.txt.

# Flux TTS overview

Deepgram Flux TTS is text-to-speech built for real-time conversations: a model and API designed for the realities of a voice agent pipeline, not a one-shot text-to-audio pipe. It's served on the `/v2/speak` endpoint and shares one set of Flux TTS voices across two transports. When a user barges in, `Interrupt` reports exactly what they heard (`text_spoken`) — the hard part of agent state reconciliation, answered by the API instead of reconstructed by hand.

## Two transports, one voice family

| Transport                                  | Endpoint                                 | Input text limit                                                                                                                                                         | Best for                                                                                                        |
| ------------------------------------------ | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| **Real-time / conversational** (WebSocket) | `wss://api.deepgram.com/v2/speak`        | No per-message character limit; sessions close after 1 hour, or after 60 s with no client message. See [session limits](/docs/flux-tts/feature-overview#session-limits). | Live voice agents: stream LLM tokens in, stream audio back, interrupt and resume across turns                   |
| **Batch / pre-recorded** (REST)            | `POST https://api.deepgram.com/v2/speak` | 2,000 characters per request                                                                                                                                             | Pre-generating fixed audio (IVR prompts, notifications, audiobook lines) where the whole text is known up front |

REST requests that exceed the limit return HTTP `413`. Split longer inputs at sentence boundaries into chunks of 2,000 characters or fewer and send each chunk in a separate request. See the [text chunking guide](/docs/text-chunking-for-tts-optimization).

Not sure which to use? See [Batch vs Streaming](/docs/flux-tts/batch-vs-streaming).

## Why Flux TTS

* **Streaming-first** — Stream LLM tokens straight into the socket; the server places flush boundaries internally.
* **Turn-based lifecycle** — Each agent response is a turn with a clean start/finish, reported per turn.
* **Cross-turn voice consistency** — Conversational state persists across turns, so tone carries forward. See [Cross-turn context](/docs/flux-tts/context).

On barge-in, `Interrupt` reports exactly what the user heard, and mid-stream `Configure` adjusts speed without reconnecting.

## Start here

* [Real-Time Getting Started](/docs/flux-tts/quickstart)
* [Batch (REST) Getting Started](/docs/flux-tts/batch)
* [Batch vs Streaming](/docs/flux-tts/batch-vs-streaming)
* [Build a Flux TTS Voice Agent](/docs/flux-tts/voice-agent)
* [Migrating from Aura](/docs/flux-tts/migrating)

---