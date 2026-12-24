from livekit.agents import llm
from livekit.plugins import openai

decision_model = openai.DecisionModel(model="gpt-6-luna")

response = await decision_model.evaluate(
    input="user: I've been on hold for twenty minutes. Let me talk to a person.",
    decisions={
        "handoff": llm.Probability("The caller asks to speak with a person."),
        "frustration": llm.Score(
            "How frustrated is the caller?",
            levels=["Calm", "Annoyed", "Angry"],
        ),
    },
)

