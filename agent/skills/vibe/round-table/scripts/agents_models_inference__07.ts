import { inference } from '@livekit/agents';

// Apply low priority to every request from this LLM instance
const evalLlm = new inference.LLM({
    model: "google/gemma-4-31b-it",
    inferenceClass: "low",
});

// Or override it for a single request
const stream = evalLlm.chat({ chatCtx, inferenceClass: "low" });

