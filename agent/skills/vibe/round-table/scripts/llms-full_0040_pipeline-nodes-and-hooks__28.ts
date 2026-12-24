import { voice } from '@livekit/agents';
import { AudioFrame } from '@livekit/rtc-node';
import { SoundTouch } from 'soundtouchjs';

function createAgent(speedFactor = 1.2) {
  async function* processAudioStream(source: AsyncIterable<AudioFrame>): AsyncIterable<AudioFrame> {
    const soundTouch = new SoundTouch();
    soundTouch.tempo = speedFactor;
    let sampleRate = 24000;
    let channels = 1;

    // pull every stretched frame SoundTouch has buffered so far
    function* drain() {
      const output = soundTouch.outputBuffer;
      while (output.frameCount > 0) {
        const frames = output.frameCount;
        const interleaved = new Float32Array(frames * 2);
        output.receiveSamples(interleaved, frames);

        const data = new Int16Array(frames);
        for (let f = 0; f < frames; f++) {
          const sample = Math.max(-1, Math.min(1, interleaved[f * 2]));
          data[f] = Math.round(sample * 0x7fff);
        }
        yield new AudioFrame(data, sampleRate, channels, frames);
      }
    }

    for await (const frame of source) {
      sampleRate = frame.sampleRate;
      channels = frame.channels;

      // duplicate the mono channel into interleaved stereo floats
      const samples = frame.samplesPerChannel;
      const stereo = new Float32Array(samples * 2);
      for (let f = 0; f < samples; f++) {
        const sample = frame.data[f] / 0x8000;
        stereo[f * 2] = sample;
        stereo[f * 2 + 1] = sample;
      }

      soundTouch.inputBuffer.putSamples(stereo, 0, samples);
      soundTouch.process();
      yield* drain();
    }

    soundTouch.process();
    yield* drain();
  }

  return voice.Agent.create({
    instructions: 'You are a helpful voice AI assistant.',
    async ttsNode(ctx, text, modelSettings) {
      const source = await voice.Agent.default.ttsNode(ctx.agent, text, modelSettings);
      return source ? processAudioStream(source) : null;
    },
    async realtimeAudioOutputNode(ctx, audio, modelSettings) {
      const source = await voice.Agent.default.realtimeAudioOutputNode(
        ctx.agent,
        audio,
        modelSettings,
      );
      return source ? processAudioStream(source) : null;
    },
  });
}

