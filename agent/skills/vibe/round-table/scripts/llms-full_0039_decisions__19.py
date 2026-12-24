@guardrail.on_user_turn(
    decisions={
        "agrees": llm.Probability("The caller agrees to have the call recorded."),
        "refuses": llm.Probability("The caller refuses to have the call recorded."),
    },
    input="history",
)
def confirm_recording(ev: GuardrailDecisionEvent) -> SteerResponse | None:
    if ev.get("agrees", 0.0) > 0.9:
        guardrail.update_options(confirm_recording, enabled=False)
        return SteerResponse(tool_calls="start_recording")
    if ev.get("refuses", 0.0) > 0.8:
        guardrail.update_options(confirm_recording, enabled=False)
        return SteerResponse("The caller declined recording. Don't ask again.")
    # The answer isn't clear. The check stays on, and the LLM replies as usual.
    return None

# Start with the check off. Turn it on when the agent asks for consent.
guardrail.update_options(confirm_recording, enabled=False)

