from livekit import api

req = api.StartEgressRequest(
    room_name="my-room",
    media=api.MediaSource(video_track_id="TR_VIDEO_TRACK_ID"),
    preset=api.EncodingOptionsPreset.PASSTHROUGH,
    outputs=[api.Output(file=api.FileOutput(filepath="my-track"))],
    storage=api.StorageConfig(s3=api.S3Upload(bucket="my-bucket")),
)
async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_egress(req)

