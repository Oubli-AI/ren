import { AudioStream } from '@livekit/rtc-node';
import * as aiCoustics from '@livekit/plugins-ai-coustics';
// import * as krisp from '@livekit/agents-plugin-krisp';

const stream = new AudioStream(track, {
  noiseCancellation: aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfS }),
  // or aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfL })
  // or krisp.voiceIsolation()
  // or krisp.voiceIsolationTelephony()  // tuned for SIP participants
});

