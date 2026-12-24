import * as aiCoustics from '@livekit/plugins-ai-coustics';

// ... session and agentsetup

await session.start({
  room: ctx.room,
  agent: myAgent,
  inputOptions: {
    textEnabled: true,
    audioEnabled: true,
    videoEnabled: true,
    noiseCancellation: aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfS }),
    participantIdentity: "user_123",
  },
  outputOptions: {
    syncTranscription: false,
  },
});

