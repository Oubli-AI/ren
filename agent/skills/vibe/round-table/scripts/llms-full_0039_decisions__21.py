decision_model = inference.DecisionModel(
    "openai/gpt-6-luna-decisions",
    fallback=["google/gemini-decision-1"],
)

