import { llm } from '@livekit/agents';
import * as hume from '@livekit/agents-plugin-hume';

const decisionModel = new hume.DecisionModel();

// frames: an array of AudioFrame objects with the audio of the call
const response = await decisionModel.evaluate({
  audio: frames,
  input: 'A support call between a voice AI agent and a caller.',
  decisions: {
    frustrated: new llm.Probability('Does the caller sound frustrated?'),
    naturalness: new llm.Score('How natural does the agent sound?', [
      'Not at all',
      '2',
      '3',
      '4',
      'Extremely',
    ]),
  },
});

