from livekit.agents.metrics import DecisionMetrics


def on_metrics(metrics: DecisionMetrics) -> None:
    print(metrics.duration, metrics.input_tokens, metrics.output_tokens)


decision_model.on("metrics_collected", on_metrics)

