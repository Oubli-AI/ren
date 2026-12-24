import { audioFramesFromFile, voice } from '@livekit/agents';

const customAudio = 'path/to/error_message.ogg';

session.on(voice.AgentSessionEventTypes.Error, (ev) => {
  if (ev.error.recoverable) {
    return;
  }

  // Bypass TTS by providing pre-recorded audio frames
  session.say(
    "I'm sorry, I'm having trouble connecting right now. Please try again shortly.",
    {
      audio: audioFramesFromFile(customAudio),
      allowInterruptions: false,
    },
  );
});

