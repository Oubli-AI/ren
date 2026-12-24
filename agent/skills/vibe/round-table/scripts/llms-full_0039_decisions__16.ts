function checkTurn(ev: beta.GuardrailDecisionEvent): beta.BlockResponse | undefined {
  if (!(session.currentAgent instanceof SupportAgent)) {
    return undefined;
  }
  if (Number(ev.get('abusive', 0)) > 0.8) {
    return new beta.BlockResponse("I can't respond to that.");
  }
  return undefined;
}

guardrail.onUserTurn({
  decisions: { abusive: new llm.Probability('The caller is abusive or threatening.') },
})(checkTurn);

