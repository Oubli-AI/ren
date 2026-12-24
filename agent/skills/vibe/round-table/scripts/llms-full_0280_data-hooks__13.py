# `avatar` is the AvatarSession you created (see the virtual avatar overview)
@avatar.on("metrics_collected")
def _on_avatar_metrics(m):
    if m.session_started_time and m.avatar_joined_time:
        join_latency = m.avatar_joined_time - m.session_started_time
        print(f"Avatar joined in {join_latency:.3f}s")
    if m.playback_latency:
        print(f"Playback latency: {m.playback_latency:.3f}s")

