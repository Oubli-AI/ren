const assistant = new voice.Agent({
  instructions: 'You are a helpful voice AI assistant.',
  tools: {
    weather: llm.tool({
      description: 'Get the weather in a location',
      parameters: z.object({
      location: z.string().describe('The location to get the weather for'),
      }),
      execute: async ({ location: string }) => {
        const response = await fetch(`https://wttr.in/${location}?format=%C+%t`);
        if (!response.ok) {
          throw new Error(`Weather API returned status: ${response.status}`);
        }
        const weather = await response.text();
        return `The weather in ${location} right now is ${weather}.`;
      },
    }),
  },
});

// ... Add this after the await ctx.connect()

const participant = await ctx.waitForParticipant();
let initialChatText = 'Say "How can I help you today?"';

if (participant.kind === ParticipantKind.SIP) {
  // Add a custom message based on caller's phone number
  initialChatText =
    'Find the location for the area code from phone number ' +
    participant.attributes['sip.phoneNumber'] +
    ' and say "Hi, I see you're calling from area code," ' +
    'my area code. Pause, then tell me the general weather for the area.';

  const chatCtx = session.chatCtx.copy();
  chatCtx.addMessage({
    role: 'assistant',
    content: initialChatText,
  });
  assistant.updateChatCtx(chatCtx);
}

// ... rest of your entrypoint function

