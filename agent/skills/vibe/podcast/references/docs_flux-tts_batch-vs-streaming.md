> For clean Markdown of any page, append .md to the page URL.
> For a complete documentation index, see https://developers.deepgram.com/llms.txt.

# Batch vs streaming: which should I use?

Deepgram Flux TTS is served on `/v2/speak` over two transports against the same voices. They're not tiers — pick by how the audio is consumed.

## The short answer

* **Building a voice agent or any live, conversational experience?** Use **[streaming](/docs/flux-tts/quickstart)** (WebSocket) — it streams audio as text arrives and keeps prosody consistent across turns.
* **Pre-rendering audio you know up front** (IVR prompts, notifications, audiobook lines)? Use **[batch](/docs/flux-tts/batch)** (REST).

## Side by side

|                                     | Streaming (WebSocket)                                                                                                                                                    | Batch (REST)                                                                                     |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------ |
| Endpoint                            | `wss://api.deepgram.com/v2/speak`                                                                                                                                        | `POST https://api.deepgram.com/v2/speak`                                                         |
| Input                               | Text streamed in as it's produced (LLM tokens)                                                                                                                           | One complete block of text                                                                       |
| Input text limit                    | No per-message character limit; sessions close after 1 hour, or after 60 s with no client message. See [session limits](/docs/flux-tts/feature-overview#session-limits). | 2,000 characters per request                                                                     |
| Output                              | Audio streams back incrementally                                                                                                                                         | One HTTP response; the body streams back in chunks as audio is generated                         |
| Time-to-first-byte                  | Low: synthesis starts on the first text tokens, before the full text exists                                                                                              | First audio bytes arrive before the whole clip is generated; the full text must be sent up front |
| Interruption / barge-in             | Yes — `Interrupt` with spoken-text feedback                                                                                                                              | N/A                                                                                              |
| Turn lifecycle & cross-turn context | Yes                                                                                                                                                                      | N/A (stateless request/response)                                                                 |
| Mid-stream control                  | `Configure` speed mid-session                                                                                                                                            | Fixed per request (`speed` query parameter)                                                      |
| Encodings                           | Raw `linear16` / `mulaw` / `alaw`                                                                                                                                        | Containerized/compressed too: `mp3` (default), `opus`, `flac`, `aac`                             |
| Operational model                   | Long-lived connection, lifecycle to manage                                                                                                                               | Stateless: simple retries, high fan-out                                                          |

REST requests that exceed the limit return HTTP `413`. Split longer inputs at sentence boundaries into chunks of 2,000 characters or fewer and send each chunk in a separate request. See the [text chunking guide](/docs/text-chunking-for-tts-optimization).

## Choose streaming when

* The text is produced incrementally (you're streaming from an LLM).
* The user may barge in mid-response — `Interrupt` cancels in-flight synthesis and reports what they heard.
* You want the lowest possible time-to-first-audio in a back-and-forth conversation.
* You want tone to carry across turns.

## Choose batch when

* The full text is known before you synthesize.
* You're pre-generating reusable assets (prompts, notifications, narration).
* You want a stateless request/response with easy retries and high concurrency, and don't need to stream text in or interrupt playback.

## Related resources

* [Real-Time / Conversational Getting Started](/docs/flux-tts/quickstart)
* [Batch (REST) Getting Started](/docs/flux-tts/batch)
* [Build a Flux TTS Voice Agent](/docs/flux-tts/voice-agent)

---