import { voice } from '@livekit/agents';
import * as trugen from '@livekit/agents-plugin-trugen';

const session = new voice.AgentSession({
   // ... stt, llm, tts, etc.
});

const avatar = new trugen.AvatarSession({
   avatarId: '...',  // ID of the TruGen stock avatar to use
});

// Start the avatar and wait for it to join
await avatar.start(session, room);

// Start your agent session with the user
await session.start({
   // ... room, agent, room_options, etc.
});

