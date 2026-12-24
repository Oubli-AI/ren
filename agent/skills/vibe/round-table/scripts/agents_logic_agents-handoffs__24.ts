import { voice } from '@livekit/agents';

function createAccountLookupAgent() {
  return voice.Agent.create({
    instructions: "You collect the caller's account number.",
    turnHandling: {
      turnDetection: undefined, // inherit the session's turn detection; null opts out
      endpointing: { minDelay: 1200 },
      interruption: {},
      preemptiveGeneration: {},
    },
  });
}

