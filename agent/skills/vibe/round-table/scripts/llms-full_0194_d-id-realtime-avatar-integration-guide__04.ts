import { voice } from '@livekit/agents';
import * as did from '@livekit/agents-plugin-did';

const session = new voice.AgentSession({
   // ... stt, llm, tts, etc.
});

const avatar = new did.AvatarSession({
   agentId: "...",  // ID of the D-ID avatar to use. See "Avatar setup" for details.
});

// Start the avatar and wait for it to join
await avatar.start(session, room);

// Start your agent session with the user
await session.start(
   // ... room, agent, room_options, etc.
);

