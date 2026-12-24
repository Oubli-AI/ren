decisionModel.on('metrics_collected', (metrics) => {
  console.log(metrics.durationMs, metrics.inputTokens, metrics.outputTokens);
});

