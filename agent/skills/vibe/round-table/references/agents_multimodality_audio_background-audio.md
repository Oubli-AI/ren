LiveKit docs › Build Agents › Multimodality › Speech & audio › Background audio

---

# Background audio

> Add ambient sounds, thinking sounds, and on-demand audio playback to your agent.

## Overview

To add more realism to your agent, or add additional sound effects, publish background audio. This audio is played on a separate audio track. The `BackgroundAudioPlayer` class supports on-demand playback of custom audio as well as automatic ambient and thinking sounds synchronized to the agent lifecycle.

For a complete example, see the following recipe:

- **[Background audio example in Node.js](https://github.com/livekit/agents-js/blob/main/examples/src/background_audio.ts)**: A voice AI agent with background audio for ambiance.

## Create the player

The `BackgroundAudioPlayer` class manages audio playback to a room. It can also play ambient and thinking sounds automatically during the lifecycle of the agent session, if desired.

- **`ambient_sound`** _(AudioSource | AudioConfig | list[AudioConfig])_ (optional): Ambient sound plays on a loop in the background during the agent session. See [Supported audio sources](#audio-sources) and [Multiple audio clips](#multiple-audio-clips) for more details.

- **`thinking_sound`** _(AudioSource | AudioConfig | list[AudioConfig])_ (optional): Thinking sound plays while the agent is in the "thinking" state. See [Supported audio sources](#audio-sources) and [Multiple audio clips](#multiple-audio-clips) for more details.

Create the player within your entrypoint function:

**Python**:

```python
from livekit.agents import BackgroundAudioPlayer, AudioConfig, BuiltinAudioClip

# An audio player with automated ambient and thinking sounds
background_audio = BackgroundAudioPlayer(
    ambient_sound=AudioConfig(BuiltinAudioClip.OFFICE_AMBIENCE, volume=0.8),
    thinking_sound=[
        AudioConfig(BuiltinAudioClip.KEYBOARD_TYPING, volume=0.8),
        AudioConfig(BuiltinAudioClip.KEYBOARD_TYPING2, volume=0.7),
    ],
)

# An audio player with a custom ambient sound played on a loop
background_audio = BackgroundAudioPlayer(
    ambient_sound="/path/to/my-custom-sound.mp3",
)

# An audio player for on-demand playback only
background_audio = BackgroundAudioPlayer()

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const backgroundAudio = new voice.BackgroundAudioPlayer({
    ambientSound: {
            source: voice.BuiltinAudioClip.OFFICE_AMBIENCE,
            volume: 0.8,
    },
    thinkingSound: [
        { source: voice.BuiltinAudioClip.KEYBOARD_TYPING, volume: 0.8 },
        { source: voice.BuiltinAudioClip.KEYBOARD_TYPING2, volume: 0.7 },
    ],
});

// An audio player with a custom ambient sound played on a loop
const backgroundAudio2 = new voice.BackgroundAudioPlayer({
    ambientSound: "/path/to/my-custom-sound.mp3",
});

// An audio player for on-demand playback only
const backgroundAudio3 = new voice.BackgroundAudioPlayer();

```

## Start and stop the player

Call the `start` method after room connection and after starting the agent session. Pass the `room` and `agent_session` to `start()`. Ambient sounds, if any, begin playback immediately.

**Python**:

```python
await background_audio.start(room=ctx.room, agent_session=session)

```

---

**Node.js**:

```typescript
await backgroundAudio.start({ room: ctx.room, agentSession: session });

```

To stop and clean up the player, call the `aclose` (or `close` in Node.js) method. You must create a new player instance if you want to start again.

**Python**:

```python
await background_audio.aclose()

```

---

**Node.js**:

```typescript
await backgroundAudio.close();

```

## Play audio on-demand

You can play audio at any time, after starting the player, with the `play` method.

- **`audio`** _(AudioSource | AudioConfig | list[AudioConfig])_: The audio source or a probabilistic list of sources to play. To learn more, see [Supported audio sources](#audio-sources) and [Multiple audio clips](#multiple-audio-clips).

- **`loop`** _(boolean)_ (optional) - Default: `False`: Set to `True` to continuously loop playback.

For example, if you created `background_audio` in the [previous example](#create-the-player), you can play an audio file like this:

**Python**:

```python
background_audio.play("/path/to/my-custom-sound.mp3")

```

---

**Node.js**:

```typescript
backgroundAudio.play("/path/to/my-custom-sound.mp3");

```

The `play` method returns a `PlayHandle` which you can use to await or cancel the playback.

The following example uses the handle to await playback completion:

**Python**:

```python
# Wait for playback to complete
await background_audio.play("/path/to/my-custom-sound.mp3")

```

---

**Node.js**:

```typescript
const handle = await backgroundAudio.play("/path/to/my-custom-sound.mp3");

```

The next example shows the handle's `stop` method, which stops playback early:

**Python**:

```python
handle = background_audio.play("/path/to/my-custom-sound.mp3")
await(asyncio.sleep(1))
handle.stop() # Stop playback early

```

---

**Node.js**:

```typescript
const handle = backgroundAudio.play("/path/to/my-custom-sound.mp3");
await new Promise(resolve => setTimeout(resolve, 1000));
handle.stop(); // Stop playback early

```

### Fade audio in and out

Available in:
- [ ] Node.js
- [x] Python

To smooth the start and end of playback, set the `fade_in` and `fade_out` parameters on [`AudioConfig`](#multiple-audio-clips). Both fades use an equal-power curve, which applies a sinusoidal volume ramp that maintains more consistent perceived loudness than a linear fade. This produces smoother-sounding transitions at the beginning and end of playback.

With a nonzero `fade_out`, calling `stop()` starts the fade instead of cutting playback immediately. The handle isn't done until the fade completes, so `wait_for_playout()` returns after the fade-out finishes.

```python
handle = background_audio.play(
    AudioConfig(BuiltinAudioClip.OFFICE_AMBIENCE, volume=0.8, fade_in=1.0, fade_out=2.0)
)
await asyncio.sleep(5)

handle.stop()  # Starts a 2-second fade-out instead of stopping immediately
await handle.wait_for_playout()  # Returns after the fade-out completes

```

## Multiple audio clips

You can pass a list of audio sources to any of `play`, `ambient_sound`, or `thinking_sound`. The player selects a single entry in the list based on the `probability` parameter. This is useful to avoid repetitive sound effects. To allow for the possibility of no audio at all, ensure the sum of the probabilities is less than 1.

`AudioConfig` has the following properties:

- **`source`** _(AudioSource)_: The audio source to play. See [Supported audio sources](#audio-sources) for more details.

- **`volume`** _(float)_ (optional) - Default: `1`: The volume at which to play the given audio.

- **`probability`** _(float)_ (optional) - Default: `1`: The relative probability of selecting this audio source from the list.

- **`fade_in`** _(float)_ (optional) - Default: `0`: Available in:
- [ ] Node.js
- [x] Python

Duration in seconds to ramp the volume from 0 up to `volume` when playback starts. A value of `0` starts playback at full volume. See [Fade audio in and out](#fade-in-out) for more details.

- **`fade_out`** _(float)_ (optional) - Default: `0`: Available in:
- [ ] Node.js
- [x] Python

Duration in seconds to ramp the volume down to 0 when you call `stop()` on the play handle. A value of `0` stops playback immediately. See [Fade audio in and out](#fade-in-out) for more details.

**Python**:

```python
# Play the KEYBOARD_TYPING sound with an 80% probability and the KEYBOARD_TYPING2 sound with a 20% probability
background_audio.play([
    AudioConfig(BuiltinAudioClip.KEYBOARD_TYPING, volume=0.8, probability=0.8),
    AudioConfig(BuiltinAudioClip.KEYBOARD_TYPING2, volume=0.7, probability=0.2),
])

```

---

**Node.js**:

```typescript
// Play the KEYBOARD_TYPING sound with an 80% probability and the KEYBOARD_TYPING2 sound with a 20% probability
backgroundAudio.play([
    { source: voice.BuiltinAudioClip.KEYBOARD_TYPING, volume: 0.8, probability: 0.8 },
    { source: voice.BuiltinAudioClip.KEYBOARD_TYPING2, volume: 0.7, probability: 0.2 },
])

```

## Supported audio sources

The following audio sources are supported:

### Local audio file

Pass a string path to any local audio file. The player decodes files with FFmpeg. In Python, it uses [PyAV](https://github.com/PyAV-Org/PyAV) and supports all common audio formats, including MP3, WAV, AAC, FLAC, OGG, Opus, WebM, and MP4. In Node.js, the Agents framework includes a prebuilt FFmpeg binary for most platforms. To learn more, see [FFmpeg](https://docs.livekit.io/deploy/agents/builds.md#ffmpeg).

> 💡 **WAV files**
> 
> In Python, the player uses an optimized custom decoder to load WAV data directly to audio frames, without the overhead of FFmpeg. For small files, WAV is the highest-efficiency option.

### Built-in audio clips

The following built-in audio clips are available by default for common sound effects:

- `BuiltinAudioClip.OFFICE_AMBIENCE`: Chatter and general background noise of a busy office.
- `BuiltinAudioClip.KEYBOARD_TYPING`: The sound of an operator typing on a keyboard, close to their microphone.
- `BuiltinAudioClip.KEYBOARD_TYPING2`: A shorter version of `KEYBOARD_TYPING`.

### Raw audio frames

Pass an `AsyncIterator[rtc.AudioFrame]` to play raw audio frames from any source.

## Additional resources

- **[Background audio example in Node.js](https://github.com/livekit/agents-js/blob/main/examples/src/background_audio.ts)**: A voice AI agent with background audio for ambiance.

- **[Speech & audio overview](https://docs.livekit.io/agents/multimodality/audio.md)**: Control agent speech, handle interruptions, and initiate speech.

---

This document was rendered at 2026-12-24T14:31:42.861Z.
For the latest version of this document, see [https://docs.livekit.io/agents/multimodality/audio/background-audio.md](https://docs.livekit.io/agents/multimodality/audio/background-audio.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).