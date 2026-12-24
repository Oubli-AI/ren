import { inference, llm } from '@livekit/agents';

const decisionModel = new inference.DecisionModel({ model: 'openai/gpt-6-luna-decisions' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    intent: new llm.Choice('What does the caller want?', {
      booking: 'Make or change a reservation',
      billing: 'Ask about a charge or a refund',
      other: 'Anything else',
    }),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

for (const [name, result] of Object.entries(response.results)) {
  console.log(name, result.value);
}

