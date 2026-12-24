import * as aiCoustics from '@livekit/plugins-ai-coustics';
// import * as krisp from '@livekit/agents-plugin-krisp';

// ...
await session.start({
  // ...,
  inputOptions: {
    noiseCancellation: aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfS }),
    // or aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfL })
    // or krisp.voiceIsolation()
    // or krisp.voiceIsolationTelephony() // tuned for SIP participants
  },
});
// ...

