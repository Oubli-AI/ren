function confirmRecording(ev: beta.GuardrailDecisionEvent): beta.SteerResponse | undefined {
  if (Number(ev.get('agrees', 0)) > 0.9) {
    guardrail.updateOptions(confirmRecording, { enabled: false });
    return new beta.SteerResponse({ toolCalls: 'startRecording' });
  }
  if (Number(ev.get('refuses', 0)) > 0.8) {
    guardrail.updateOptions(confirmRecording, { enabled: false });
    return new beta.SteerResponse("The caller declined recording. Don't ask again.");
  }
  // The answer isn't clear. The check stays on, and the LLM replies as usual.
  return undefined;
}

guardrail.onUserTurn({
  decisions: {
    agrees: new llm.Probability('The caller agrees to have the call recorded.'),
    refuses: new llm.Probability('The caller refuses to have the call recorded.'),
  },
  input: 'history',
})(confirmRecording);

// Start with the check off. Turn it on when the agent asks for consent.
guardrail.updateOptions(confirmRecording, { enabled: false });

