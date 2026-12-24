from livekit.agents import inference

# Apply low priority to every request from this LLM instance
eval_llm = inference.LLM(
    model="google/gemma-4-31b-it",
    inference_class="low",
)

# Or override it for a single request
stream = eval_llm.chat(chat_ctx=chat_ctx, inference_class="low")

