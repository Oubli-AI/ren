import * as phonic from '@livekit/agents-plugin-phonic';

const session = new voice.AgentSession({
   llm: new phonic.realtime.RealtimeModel({ voice: "sabrina" }),
});

