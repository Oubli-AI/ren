function checkIdentity(ev: beta.GuardrailDecisionEvent): undefined {
  if (Number(ev.get('verified', 0)) > 0.9) {
    guardrail.updateOptions(checkIdentity, { enabled: false });
  }
  return undefined;
}

guardrail.onUserTurn({
  decisions: { verified: new llm.Probability('The caller confirmed their identity.') },
})(checkIdentity);

