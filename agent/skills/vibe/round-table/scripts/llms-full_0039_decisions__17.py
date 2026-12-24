@guardrail.on_user_turn(
    decisions={
        "wants_person": llm.Probability("The caller asks to speak with a person."),
        "booking_question": llm.Probability("The caller asks about an existing booking."),
    },
)
def route(ev: GuardrailDecisionEvent) -> SteerResponse | None:
    if ev.get("wants_person", 0.0) > 0.8:
        # The transfer_to_human tool runs before the LLM replies. It speaks its own hold message
        # and returns nothing, so the LLM doesn't reply.
        return SteerResponse(tool_calls="transfer_to_human")
    if ev.get("booking_question", 0.0) > 0.8:
        # The LLM must call look_up_booking and writes the arguments itself.
        return SteerResponse(tool_choice="look_up_booking")
    return None

