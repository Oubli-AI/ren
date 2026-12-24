import { llm, stt, tts, voice } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';
import * as cartesia from '@livekit/agents-plugin-cartesia';
import * as deepgram from '@livekit/agents-plugin-deepgram';
import * as inworld from '@livekit/agents-plugin-inworld';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
  stt: new stt.FallbackAdapter({
    sttInstances: [new deepgram.STT(), new assemblyai.STT()],
  }),
  llm: new llm.FallbackAdapter({
    llms: [
      new openai.LLM({ model: 'gpt-4o' }),
      openai.LLM.withAzure({ model: 'gpt-4o' }),
    ],
  }),
  tts: new tts.FallbackAdapter({
    ttsInstances: [new cartesia.TTS(), new inworld.TTS()],
  }),
});

