const report = await track.getRTCStatsReport();
report?.forEach((stat) => {
  if (stat.type !== 'inbound-rtp' || !stat.jitterBufferEmittedCount) {
    return;
  }
  const avgDelayMs = (1000 * stat.jitterBufferDelay) / stat.jitterBufferEmittedCount;
  console.log(`Average buffering delay: ${avgDelayMs.toFixed(1)} ms`);
});

