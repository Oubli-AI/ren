from livekit.agents import inference, llm
from livekit.plugins import microsoft_ai

decision_model = llm.DecisionModelFallbackAdapter(
    [
        inference.DecisionModel("openai/gpt-6-luna-decisions"),
        microsoft_ai.DecisionModel(),
    ]
)

