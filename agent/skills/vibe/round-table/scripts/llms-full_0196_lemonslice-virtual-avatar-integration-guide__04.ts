import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as lemonslice from '@livekit/agents-plugin-lemonslice';

const avatar = new lemonslice.AvatarSession({
  agentImage: join(dirname(fileURLToPath(import.meta.url)), 'avatar.jpg'),
  agentPrompt: 'Be expressive in your movements and use your hands while talking.',
});

