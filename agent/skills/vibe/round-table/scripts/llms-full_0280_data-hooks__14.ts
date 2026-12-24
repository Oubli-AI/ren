// `avatar` is the AvatarSession you created (see the virtual avatar overview)
avatar.on('metrics_collected', (m) => {
  if (m.sessionStartedAt !== undefined && m.avatarJoinedAt !== undefined) {
    console.log(`Avatar joined in ${m.avatarJoinedAt - m.sessionStartedAt}ms`);
  }
  if (m.playbackLatencyMs !== undefined) {
    console.log(`Playback latency: ${m.playbackLatencyMs}ms`);
  }
});

