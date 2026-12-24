from livekit.agents import inference, llm

decision_model = inference.DecisionModel("openai/gpt-6-luna-decisions")

response = await decision_model.evaluate(
    input="user: I've been on hold for twenty minutes. Let me talk to a person.",
    decisions={
        "handoff": llm.Probability("The caller asks to speak with a person."),
        "intent": llm.Choice(
            "What does the caller want?",
            options={
                "booking": "Make or change a reservation",
                "billing": "Ask about a charge or a refund",
                "other": "Anything else",
            },
        ),
        "frustration": llm.Score(
            "How frustrated is the caller?",
            levels=["Calm", "Annoyed", "Angry"],
        ),
    },
)

for name, result in response.results.items():
    print(name, result.value)

