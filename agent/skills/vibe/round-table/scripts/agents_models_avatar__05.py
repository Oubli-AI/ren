from livekit.agents.voice.avatar import DataStreamAudioOutput

AVATAR_IDENTITY = "avatar_worker"

session.output.audio = DataStreamAudioOutput(
    ctx.room,
    destination_identity=AVATAR_IDENTITY,
    wait_playback_start=True,
)

