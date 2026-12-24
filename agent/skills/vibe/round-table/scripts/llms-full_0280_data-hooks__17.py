from collections import defaultdict
from livekit.agents import metrics, MetricsCollectedEvent
from livekit.agents.metrics import EOUMetrics, LLMMetrics, TTSMetrics

turn_metrics: dict[str, dict[str, float]] = defaultdict(dict)

@session.on("metrics_collected")
def _on_metrics_collected(ev: MetricsCollectedEvent):
    metrics.log_metrics(ev.metrics)

    m = ev.metrics
    sid = getattr(m, "speech_id", None)
    if sid is None:
        return

    if isinstance(m, EOUMetrics):
        turn_metrics[sid]["eou_delay"] = m.end_of_utterance_delay
    elif isinstance(m, LLMMetrics):
        turn_metrics[sid]["llm_ttft"] = m.ttft
    elif isinstance(m, TTSMetrics):
        turn_metrics[sid]["tts_ttfb"] = m.ttfb

async def log_turn_latencies():
    for sid, parts in turn_metrics.items():
        total = sum(parts.values())
        logger.info(f"Turn {sid}: {parts} total={total:.3f}s")

ctx.add_shutdown_callback(log_turn_latencies)

