import { log, tts, voice } from '@livekit/agents';
import * as cartesia from '@livekit/agents-plugin-cartesia';
import * as inworld from '@livekit/agents-plugin-inworld';
import type { EventEmitter } from 'node:events';

// Inside your entry function
const fallbackTts = new tts.FallbackAdapter({
  ttsInstances: [new cartesia.TTS(), new inworld.TTS()],
});

// The TTS event types don't include availability events, so listen through EventEmitter
const emitter: EventEmitter = fallbackTts;
emitter.on('tts_availability_changed', (ev: tts.AvailabilityChangedEvent) => {
  const state = ev.available ? 'available' : 'unavailable';
  log().warn(`${ev.tts.label} is ${state}`);
});

const session = new voice.AgentSession({
  tts: fallbackTts,
  // ... stt, llm, etc.
});

