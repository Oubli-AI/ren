function createAssistant(initialVolume: number) {
  let volume = initialVolume;

  function adjustVolumeInFrame(frame: AudioFrame): AudioFrame {
    const audioData = new Int16Array(frame.data);
    const volumeMultiplier = Math.max(0, Math.min(volume, 100)) / 100.0;

    const processedData = new Int16Array(audioData.length);
    for (let i = 0; i < audioData.length; i++) {
      const floatSample = audioData[i]! / 32767.0;
      const adjustedSample = floatSample * volumeMultiplier;
      processedData[i] = Math.round(adjustedSample * 32767.0);
    }

    return new AudioFrame(processedData, frame.sampleRate, frame.channels, frame.samplesPerChannel);
  }

  async function* adjustVolumeInStream(
    audioStream: AsyncIterable<AudioFrame>,
  ): AsyncIterable<AudioFrame> {
    for await (const frame of audioStream) {
      yield adjustVolumeInFrame(frame);
    }
  }

  return voice.Agent.create({
    instructions: `You are a helpful voice AI assistant. Your starting volume level is ${initialVolume}.`,
    tools: [
      llm.tool({
        name: 'setVolume',
        description: 'Set the volume of the audio output.',
        parameters: z.object({
          volume: z
            .number()
            .min(0)
            .max(100)
            .describe('The volume level to set. Must be between 0 and 100.'),
        }),
        execute: async ({ volume: nextVolume }) => {
          volume = nextVolume;
          return `Volume set to ${nextVolume}`;
        },
      }),
    ],
    // Audio node used by STT-LLM-TTS pipeline models
    async ttsNode(ctx, text, modelSettings) {
      const baseStream = await voice.Agent.default.ttsNode(
        ctx.agent,
        text,
        modelSettings,
      );
      return baseStream ? adjustVolumeInStream(baseStream) : null;
    },
    // Audio node used by realtime models
    async realtimeAudioOutputNode(ctx, audio, modelSettings) {
      const baseStream = await voice.Agent.default.realtimeAudioOutputNode(
        ctx.agent,
        audio,
        modelSettings,
      );
      return baseStream ? adjustVolumeInStream(baseStream) : null;
    },
  });
}

