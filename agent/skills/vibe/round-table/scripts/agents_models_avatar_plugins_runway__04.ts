import { voice } from '@livekit/agents';
import * as runway from '@livekit/agents-plugin-runway';

const session = new voice.AgentSession({
   // ... stt, llm, tts, etc.
});

const avatar = new runway.AvatarSession({
   avatarId: '...',  // ID of the custom Runway character to use
});

// Start the avatar and wait for it to join
await avatar.start(session, room);

// Start your agent session with the user
await session.start({
   // ... room, agent, room_options, etc.
});

