from livekit.agents import llm
from livekit.plugins import hume

decision_model = hume.DecisionModel()

response = await decision_model.evaluate(
    audio=frames,
    input="A support call between a voice AI agent and a caller.",
    decisions={
        "frustrated": llm.Probability("Does the caller sound frustrated?"),
    },
)

