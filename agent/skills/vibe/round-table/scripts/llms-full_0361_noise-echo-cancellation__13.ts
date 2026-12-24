import * as krisp from '@livekit/agents-plugin-krisp';

const noiseCancellation = krisp.voiceIsolation();

// ...

noiseCancellation.setNoiseSuppressionLevel(100);

