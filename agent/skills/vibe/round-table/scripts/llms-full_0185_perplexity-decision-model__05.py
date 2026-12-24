from livekit.plugins import perplexity

decision_model = perplexity.DecisionModel(
    model="pplx-decider-latest",
    mode="web_grounding",
)

