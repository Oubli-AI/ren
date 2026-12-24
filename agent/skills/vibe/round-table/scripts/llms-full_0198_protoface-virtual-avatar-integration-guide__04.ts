import { voice } from '@livekit/agents';
import * as protoface from '@livekit/agents-plugin-protoface';

const session = new voice.AgentSession({
   // ... stt, llm, tts, etc.
});

const avatar = new protoface.AvatarSession({
   avatarId: 'av_stock_001',  // ID of the Protoface avatar to use
});

// Start the avatar and wait for it to join
await avatar.start(session, room);

// Start your agent session with the user
await session.start({
   // ... room, agent, room_options, etc.
});

