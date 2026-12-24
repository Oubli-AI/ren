from livekit.agents import inference, llm

decision_model = inference.DecisionModel("google/gemini-decision-2")

response = await decision_model.evaluate(
    input="user: I've been on hold for twenty minutes. Let me talk to a person.",
    decisions={
        "handoff": llm.Probability("The caller asks to speak with a person."),
    },
)

