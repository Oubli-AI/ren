import { voice } from '@livekit/agents';
import * as xai from '@livekit/agents-plugin-xai';

const session = new voice.AgentSession({
   llm: new xai.realtime.RealtimeModel({ 
        turnDetection: {
            type: 'server_vad',
            threshold: 0.5,
            prefix_padding_ms: 300,
            silence_duration_ms: 200,
            create_response: true,
            interrupt_response: true,
        },
    }),
});

