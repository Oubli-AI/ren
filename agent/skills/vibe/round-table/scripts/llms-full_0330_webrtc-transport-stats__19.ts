const report = await track.getRTCStatsReport();
report?.forEach((stat) => {
  if (stat.type !== 'inbound-rtp') {
    return;
  }
  console.log(`Freezes: ${stat.freezeCount} (${stat.totalFreezesDuration} s total)`);
});

