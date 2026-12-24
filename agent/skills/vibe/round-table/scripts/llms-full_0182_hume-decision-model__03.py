from livekit.agents import llm
from livekit.plugins import hume

decision_model = hume.DecisionModel()

# frames: a list of rtc.AudioFrame objects with the audio of the call
response = await decision_model.evaluate(
    audio=frames,
    input="A support call between a voice AI agent and a caller.",
    decisions={
        "frustrated": llm.Probability("Does the caller sound frustrated?"),
        "naturalness": llm.Score(
            "How natural does the agent sound?",
            levels=["Not at all", "2", "3", "4", "Extremely"],
        ),
    },
)

