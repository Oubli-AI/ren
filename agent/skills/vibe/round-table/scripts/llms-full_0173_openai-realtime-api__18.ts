import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: new openai.realtime.RealtimeModel({
      turnDetection: {
         type: 'semantic_vad',
         eagerness: 'medium',
         create_response: true,
         interrupt_response: true,
      },
   }),
});

