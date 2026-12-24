> For clean Markdown of any page, append .md to the page URL.
> For a complete documentation index, see https://developers.deepgram.com/llms.txt.

# Getting started with Flux TTS batch (REST)

The batch (REST) transport synthesizes a complete block of text and returns the audio in one HTTP response. The response body streams back in chunks as the audio is generated, so playback can start on the first bytes. Use it to pre-generate fixed audio (IVR prompts, notifications, audiobook lines) where the whole text is known up front and you don't need to stream text in or interrupt playback. For live, interruptible conversations, use the [real-time WebSocket](/docs/flux-tts/quickstart) instead (see [Batch vs Streaming](/docs/flux-tts/batch-vs-streaming)).

Batch is stateless request/response: simple retries, high fan-out, no connection lifecycle to manage. It serves the same Deepgram Flux TTS voices as the streaming transport.

## Make a request

The `text` field accepts up to 2,000 characters per REST request. Inline pronunciation controls count toward the limit in full, including their JSON markup; pause markers don't. Requests that exceed the limit return HTTP `413`. Split longer inputs at sentence boundaries into chunks of 2,000 characters or fewer and send each chunk in a separate request. See the [text chunking guide](/docs/text-chunking-for-tts-optimization).

```bash
curl "https://api.deepgram.com/v2/speak?model=flux-haley-en" \
  -H "Authorization: Token YOUR_DEEPGRAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{ "text": "Your appointment is confirmed for 3pm tomorrow." }' \
  --output audio.mp3
```

The response body is the synthesized audio in the requested encoding, streamed back as it's generated when you don't set `callback`. It has no `Content-Length`, and HTTP/1.1 clients see `Transfer-Encoding: chunked`. HTTP/2 clients see neither header. Read it as a stream to play or forward audio while the rest is still arriving. The JavaScript, Python, Java, and Rust SDKs expose the body as a stream; the Go and .NET SDKs return the complete audio once the response finishes. Per-request telemetry is returned as response headers, mirroring Deepgram Aura's REST conventions: character counts and the generic `dg-warnings` header.

## Query parameters

| Parameter          | Default              | Description                                                                                                                                                                                                                                    |
| ------------------ | -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `model`            | —                    | **Required.** A `flux-{voice}-{language}` model (e.g. `flux-haley-en`).                                                                                                                                                                        |
| `encoding`         | `mp3`                | `mp3`, `opus`, `flac`, `aac` (containerized/compressed), or raw `linear16` / `mulaw` / `alaw`.                                                                                                                                                 |
| `bit_rate`         | per-encoding default | Bit rate for compressed encodings. For `mp3`: `8000`, `16000`, `24000`, `32000`, `40000`, `48000`.                                                                                                                                             |
| `container`        | per-encoding default | Output container where applicable (e.g. `wav` for `linear16`, `ogg` for `opus`).                                                                                                                                                               |
| `sample_rate`      | model native         | Sample rate; supported values depend on `encoding`. `linear16`: `8000`, `16000`, `24000`, `32000`, `44100`, `48000`. `mulaw` / `alaw`: `8000`, `16000`. `flac`: `8000`, `16000`, `22050`, `32000`, `48000`. Not applicable to `mp3` or `opus`. |
| `speed`            | `1.0`                | Speech-rate multiplier — `0.5` to `1.5` for English voices and `0.85` to `1.15` for other languages, in `0.05` increments. Not supported by every model or language; unsupported combinations return `SPEED_NOT_SUPPORTED`.                    |
| `expressivity`     | `0`                  | **Beta.** Delivery register, `-2` (calm) to `2` (animated). See [Expressivity](/docs/tts-expressivity).                                                                                                                                        |
| `callback`         | —                    | URL to receive the result asynchronously, instead of on the response body.                                                                                                                                                                     |
| `callback_method`  | `POST`               | HTTP method for the callback request (`POST` or `PUT`).                                                                                                                                                                                        |
| `priority`         | —                    | Prioritization for asynchronous (callback) requests. Only value: `Low`.                                                                                                                                                                        |
| `tag`              | —                    | Label requests for usage reporting. Repeatable.                                                                                                                                                                                                |
| `mip_opt_out`      | `false`              | Opt out of the Model Improvement Program.                                                                                                                                                                                                      |
| `normalize_volume` | `true`               | Normalizes loudness to a consistent level across voices and requests. Set to `false` to opt out; peak limiting still applies. See [Volume normalization](/docs/tts-voice-controls#volume-normalization).                                       |

> **Info**
>
> Conversational constructs (`Flush`, `Interrupt`, `speech_id`, lifecycle events) do not apply to batch. `model`, `speed`, `expressivity`, and the media-output settings behave the same as on the [streaming surface](/docs/flux-tts/quickstart), so the contract doesn't fragment across transports. The one difference is inline pause: it's supported on batch only. See [Speed, pause, pronunciation](/docs/tts-voice-controls#combining-controls).

## When to use batch vs streaming

See [Batch vs streaming: which should I use?](/docs/flux-tts/batch-vs-streaming) for the decision guide.

## Related resources

* [Batch vs Streaming](/docs/flux-tts/batch-vs-streaming)
* [Real-Time / Conversational Getting Started](/docs/flux-tts/quickstart)
* [Voices and Languages](/docs/flux-tts/voices)
* [Media Output Settings](/docs/tts-media-output-settings)

---