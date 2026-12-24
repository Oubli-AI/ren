// Direct imports (simpler)
import { Agent, tool } from '@livekit/agents';
const agent = Agent.create({ instructions: '...', tools: [tool({ name: 'x', /* ... */ })] });

