@guardrail.on_user_turn(
    decisions={"abusive": llm.Probability("The caller is abusive or threatening.")},
)
def check_turn(ev: GuardrailDecisionEvent) -> BlockResponse | None:
    if not isinstance(session.current_agent, SupportAgent):
        return None
    if ev.get("abusive", 0.0) > 0.8:
        return BlockResponse(say="I can't respond to that.")
    return None

