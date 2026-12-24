import { llm } from '@livekit/agents';
import * as hume from '@livekit/agents-plugin-hume';

const decisionModel = new hume.DecisionModel();

const response = await decisionModel.evaluate({
  audio: frames,
  input: 'A support call between a voice AI agent and a caller.',
  decisions: {
    frustrated: new llm.Probability('Does the caller sound frustrated?'),
  },
});

