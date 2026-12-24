import { voice } from '@livekit/agents';
import * as synthesia from '@livekit/agents-plugin-synthesia';

const session = new voice.AgentSession({
  // ... stt, llm, tts, etc.
});

const avatar = new synthesia.AvatarSession(
  new synthesia.AvatarConfig({
    // IDs of the Synthesia avatars to use. See "Avatar setup" for details.
    avatarIds: [
      '03cee7ec-ac90-45ec-8c20-74a399cf3dc4',
      '2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77',
    ],
  }),
);

// Start the avatar and wait for it to join
await avatar.start(session, ctx.room);

// Start your agent session with the user
await session.start({
  // ... room, agent, etc.
});

