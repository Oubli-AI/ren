// Namespaced (supported for backward compatibility in 1.5)
import { llm, voice } from '@livekit/agents';
const agent = voice.Agent.create({ instructions: '...', tools: [llm.tool({ name: 'x', /* ... */ })] });

