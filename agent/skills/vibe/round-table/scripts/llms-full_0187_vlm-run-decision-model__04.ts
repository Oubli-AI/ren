import { llm } from '@livekit/agents';
import * as vlmrun from '@livekit/agents-plugin-vlmrun';

const decisionModel = new vlmrun.DecisionModel({ model: 'qwen/qwen3.8-27b' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

