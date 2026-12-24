@guardrail.on_user_turn(
    decisions={"verified": llm.Probability("The caller confirmed their identity.")},
)
def check_identity(ev: GuardrailDecisionEvent) -> None:
    if ev.get("verified", 0.0) > 0.9:
        guardrail.update_options(check_identity, enabled=False)
    return None

