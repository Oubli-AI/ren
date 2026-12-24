from livekit import api

req = api.StartEgressRequest(
    room_name="my-room",
    media=api.MediaSource(
        audio=api.AudioConfig(
            routes=[
                api.AudioRoute(
                    participant_kind=api.ParticipantInfo.Kind.AGENT,
                    channel=api.AudioChannel.AUDIO_CHANNEL_LEFT,
                ),
                api.AudioRoute(
                    participant_kind=api.ParticipantInfo.Kind.STANDARD,
                    channel=api.AudioChannel.AUDIO_CHANNEL_RIGHT,
                ),
            ]
        )
    ),
    outputs=[
        api.Output(
            file=api.FileOutput(
                file_type=api.EncodedFileType.OGG,
                filepath="conversation.ogg",
            )
        )
    ],
    storage=api.StorageConfig(s3=api.S3Upload(bucket="my-bucket")),
)
async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_egress(req)

