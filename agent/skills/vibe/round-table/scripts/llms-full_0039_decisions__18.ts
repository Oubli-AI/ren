guardrail.onUserTurn({
  decisions: {
    wantsPerson: new llm.Probability('The caller asks to speak with a person.'),
    bookingQuestion: new llm.Probability('The caller asks about an existing booking.'),
  },
})((ev) => {
  if (Number(ev.get('wantsPerson', 0)) > 0.8) {
    // The transferToHuman tool runs before the LLM replies. It speaks its own hold message
    // and returns nothing, so the LLM doesn't reply.
    return new beta.SteerResponse({ toolCalls: 'transferToHuman' });
  }
  if (Number(ev.get('bookingQuestion', 0)) > 0.8) {
    // The LLM must call lookUpBooking and writes the arguments itself.
    return new beta.SteerResponse({ toolChoice: 'lookUpBooking' });
  }
  return undefined;
});

