LiveKit docs › Build Agents › Multimodality › Speech & audio › Wakeword detection

---

# Wakeword detection

> Detect a spoken trigger phrase on the client to activate a voice AI agent hands-free.

## Overview

[LiveKit WakeWord](https://github.com/livekit/livekit-wakeword) detects a spoken phrase, such as `hey livekit`, in audio. Use it to start a voice conversation or trigger an action in your app. Detection runs locally, without sending audio to a server.

The toolkit uses LiveKit's own pre-trained encoders. You can use a ready-made model or train one for your own phrase with generated speech, without recording training data. Clients are available for Python, JavaScript, Swift, Rust, and ESP32.

## Why use LiveKit WakeWord

LiveKit WakeWord combines accurate detection with fast training and low CPU use. In the `hey livekit` benchmark, the standard model detects 89% of wakewords at 0.5 false alarms per hour. The micro model trades some accuracy for a smaller size and lower CPU use, and runs on ESP32.

The following table shows benchmark results for the `hey livekit` models:

| Metric | Standard (ONNX) | Micro (TFLite) |
| --- | --- | --- |
| Size | 7 MB | 451 KB |
| Detection rate at 0.5 false alarms per hour | 89% | 78% |
| CPU time per second of audio | 16.5 ms | 4.4 ms |
| Training time | 11 min | 18 min |

Each detection rate uses the threshold that allows 0.5 false alarms per hour. CPU time uses one thread with streaming audio. Training uses one RTX PRO 6000 GPU and 1,000 generated wakeword clips, and excludes initial downloads. Micro training time includes the standard teacher model.

The benchmark covers unseen voices, noisy conversations, and long-form media. It uses LiveKit Inference TTS, which might favor LiveKit models. To learn about test conditions and compare LiveKit WakeWord with other wakeword engines, see [Comparison](https://github.com/livekit/livekit-wakeword#comparison) in the LiveKit WakeWord README.

## Add detection to your app

Download a model, then use an SDK to listen for its phrase. Your app decides what to do when a detection occurs.

### Download a model

Download the standard `hey livekit` model from the [latest release](https://github.com/livekit/livekit-wakeword/releases/latest):

```shell
curl -LO https://github.com/livekit/livekit-wakeword/releases/latest/download/hey_livekit.onnx

```

> 🔥 **Models from earlier versions**
> 
> LiveKit WakeWord 2.0 doesn't load models from earlier, openWakeWord-based versions. Download the current `hey livekit` model, and retrain custom models with the current `livekit-wakeword` CLI.

The standard ONNX model is about 7 MB and works with Python, JavaScript, Swift, and Rust. For ESP32, use the 451 KB `hey_livekit_micro.tflite` model and follow the [ESP32 setup guide](https://github.com/livekit/livekit-wakeword/tree/main/client/esp32). The release also includes `hey jarvis` models. To use a different phrase, [train your own model](#train-a-custom-wakeword).

### Listen for the phrase

Choose your SDK below. The microphone examples print a message when they detect `hey livekit`; replace that message with an action in your app.

**Python**:

1. Install the library from PyPI. Add the `listener` extra to use the built-in microphone listener, which depends on PortAudio:

   ```shell
   # macOS
   brew install portaudio

   # Ubuntu/Debian
   sudo apt install portaudio19-dev

   ```

   ```shell
   pip install "livekit-wakeword[listener]"

   ```

   Python 3.11 or later is required. Runtime dependencies are `numpy` and `onnxruntime`.
2. Listen to the microphone:

   ```python
   import asyncio
   from livekit.wakeword import WakeWordModel, WakeWordListener

   model = WakeWordModel(models=["hey_livekit.onnx"])

   async def main():
       async with WakeWordListener(model, threshold=0.5, debounce=2.0) as listener:
           while True:
               detection = await listener.wait_for_detection()
               print(f"Detected {detection.name} ({detection.confidence:.2f})")

   asyncio.run(main())

   ```

For runnable Python examples, see the [Python client guide](https://github.com/livekit/livekit-wakeword/tree/main/client/python).

---

**JavaScript**:

Install `@livekit/wakeword` and the browser runtime:

```shell
pnpm add @livekit/wakeword onnxruntime-web

```

Serve `hey_livekit.onnx` at `/models/hey_livekit.onnx` and add a button to your page. Start listening from its click handler. Microphone access requires HTTPS or localhost:

```typescript
import { WakeWordListener, WakeWordModel } from '@livekit/wakeword';

const model = await WakeWordModel.create(['/models/hey_livekit.onnx']);
const listener = new WakeWordListener(model, { threshold: 0.5, debounce: 2 });

const button = document.querySelector('button');
if (button) {
  button.onclick = async () => {
    await listener.start();
    for await (const detection of listener.detections()) {
      console.log(`Detected ${detection.name} (${detection.confidence})`);
      // Connect to your agent and await the end of the session here.
    }
  };
}

```

Call `listener.stop()` to stop listening. With Vite, exclude the runtime from dependency pre-bundling so it can load its WebAssembly assets:

```typescript
import { defineConfig } from 'vite';

export default defineConfig({
  optimizeDeps: { exclude: ['onnxruntime-web'] },
});

```

For other bundlers and existing audio tracks, see the [JavaScript guide](https://github.com/livekit/livekit-wakeword/blob/main/client/js/README.md).

---

**Node.js**:

For Node.js 20 or later, install `@livekit/wakeword` and the native runtime:

```shell
pnpm add @livekit/wakeword onnxruntime-node

```

Capture mono audio with your audio library and pass `Int16Array` or `Float32Array` chunks at the configured sample rate:

```typescript
import { WakeWordModel } from '@livekit/wakeword';

const model = await WakeWordModel.create(['hey_livekit.onnx'], { sampleRate: 48000 });
const scores = await model.predict(audioFrame);
if (scores.hey_livekit >= 0.5) {
  console.log('Wakeword detected!');
}

```

Node.js requires you to supply audio. For an example using a LiveKit audio track, see the [JavaScript guide](https://github.com/livekit/livekit-wakeword/blob/main/client/js/README.md#node).

---

**Swift**:

1. Add the [`LiveKitWakeWord`](https://github.com/livekit/livekit-wakeword/tree/main/client/swift) package to your `Package.swift`:

   ```swift
   .package(url: "https://github.com/livekit/livekit-wakeword", from: "2.1.2"),

   ```
2. Add `hey_livekit.onnx` to your app bundle and listen to the microphone:

   ```swift
   import Foundation
   import LiveKitWakeWord

   let classifier = Bundle.main.url(forResource: "hey_livekit", withExtension: "onnx")!
   let model = try WakeWordModel(models: [classifier], sampleRate: 16_000)
   let listener = WakeWordListener(model: model, threshold: 0.5, debounce: 2.0)

   try await listener.start()
   for await detection in listener.detections() {
       print("Detected \(detection.name) (\(String(format: "%.2f", detection.confidence)))")
   }

   ```

   Add `NSMicrophoneUsageDescription` to your `Info.plist` (and `com.apple.security.device.audio-input` on sandboxed macOS apps) before using the listener.

A [SwiftUI demo](https://github.com/livekit/livekit-wakeword/tree/main/client/swift/Example) includes setup instructions for iOS and macOS.

---

**Rust**:

Add the `livekit-wakeword` crate to your `Cargo.toml`:

```toml
[dependencies]
livekit-wakeword = "0.2"

```

Capture mono 16-bit PCM audio with your audio library and pass chunks at the configured sample rate:

```rust
use livekit_wakeword::WakeWordModel;

let mut model = WakeWordModel::new(&["hey_livekit.onnx"], 48000)?;
let scores = model.predict(&audio_chunk)?;
if scores["hey_livekit"] >= 0.5 {
    println!("Wakeword detected!");
    model.reset()?;
}

```

Rust requires you to supply audio. To learn more, see the [crate README](https://github.com/livekit/rust-sdks/tree/main/livekit-wakeword).

The `threshold` parameter controls sensitivity: lower values detect more wakewords but can trigger more false alarms. The `debounce` parameter sets the minimum time, in seconds, between two detections of the same wakeword. Test these settings with your microphone and surroundings.

### Use a detection to start an agent

For a hands-free voice agent, listen on the client while it's idle. When the wakeword is detected, connect to a LiveKit room and [dispatch your agent](https://docs.livekit.io/agents/server/agent-dispatch.md). After the conversation ends, disconnect and resume listening. Python, browser, and Swift listeners pause after a detection until your code requests the next one, which lets you handle the conversation inside the detection loop.

For a complete implementation, see the [Python voice agent example](https://github.com/livekit-examples/hello-wakeword) or the [ESP32 voice agent example](https://github.com/livekit/livekit-wakeword/tree/main/client/esp32/examples/livekit_agent).

## Train a custom wakeword

Training uses LiveKit Inference TTS to generate speech and adapts a pre-trained encoder to recognize your phrase. You need [uv](https://docs.astral.sh/uv/) and a [LiveKit Cloud](https://cloud.livekit.io/) project for speech generation. A project on the Build plan is sufficient. A CUDA GPU or an Apple silicon Mac is recommended. Without one, training falls back to the CPU, which is much slower. Training requires Python 3.12 or later. The installation command below uses Python 3.13.

### Train via the CLI

The `livekit-wakeword` CLI generates training speech, then trains and evaluates a model for your phrase.

1. Export the `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` for your project in your shell. You can get these from the project settings in the LiveKit Cloud dashboard. These credentials are used for training speech generation, not local detection.
2. Install the training CLI:

   ```shell
   uv tool install --python 3.13 "livekit-wakeword[train]"

   ```

   Use `livekit-wakeword[tflite]` instead if you also need micro models. This extra includes the standard trainer.
3. In an empty directory, generate training speech and a held-out test set:

   ```shell
   livekit-wakeword setup --wakeword "hey robot" --eval

   ```

   The `setup` command downloads the pre-trained encoders, generates speech, and saves settings in `hey_robot.yaml`. Run subsequent commands from the same directory so they use the saved settings.
4. Train, calibrate, and export the standard model:

   ```shell
   livekit-wakeword train --wakeword "hey robot" --type standard

   ```

   This writes `hey_robot.onnx`. The first training run also downloads noise, room, and speech sources. To produce `hey_robot_micro.tflite` for ESP32, run the same command with `--type micro`. Micro training also trains a standard teacher model if one doesn't already exist.
5. Evaluate the model on the held-out test set:

   ```shell
   livekit-wakeword eval --wakeword "hey robot"

   ```

   Use `--type micro` to evaluate the micro model, or `--model /path/to/model.onnx` to evaluate a specific model. Test with your target microphones and acoustic conditions before choosing a detection threshold.

For the Python training API and additional options, see the [training guide](https://github.com/livekit/livekit-wakeword/blob/main/client/python/TRAINING.md).

### Multilingual support

Provide the phrase in its original script and pass an ISO 639-1 language code to `setup`. Speech generation uses voices that speak that language. Training and evaluation read the language from the saved config:

```shell
livekit-wakeword setup --wakeword "hola asistente" --language es --eval
livekit-wakeword train --wakeword "hola asistente"
livekit-wakeword eval --wakeword "hola asistente"

```

Close-sounding phrases teach the model what not to detect. Setup generates them automatically only for English. For other languages, add a few with `setup --hard-negative`, which you can repeat.

The output file is named after the phrase. Set `model_name` in the generated config if you need an ASCII filename. For English words outside the dictionary, use `--pronounce` to supply an ARPAbet pronunciation, such as `--pronounce "zork=Z AO1 R K"`.

## Additional resources

The following resources provide more information about LiveKit WakeWord detection.

- **[livekit-wakeword](https://github.com/livekit/livekit-wakeword)**: Source for the training toolkit, SDKs, and example apps.

- **[Python package](https://pypi.org/project/livekit-wakeword/)**: The `livekit-wakeword` package on PyPI.

- **[JavaScript client](https://github.com/livekit/livekit-wakeword/tree/main/client/js)**: Browser and Node.js detection with `@livekit/wakeword`.

- **[Benchmark methodology](https://github.com/livekit/livekit-wakeword#comparison)**: Accuracy, training time, and streaming CPU comparisons.

---

This document was rendered at 2026-12-24T14:31:42.941Z.
For the latest version of this document, see [https://docs.livekit.io/agents/multimodality/audio/wakeword.md](https://docs.livekit.io/agents/multimodality/audio/wakeword.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).