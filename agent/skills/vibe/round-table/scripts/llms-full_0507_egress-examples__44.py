from livekit import api

req = api.StartEgressRequest(
    room_name="my-room",
    template=api.TemplateSource(layout="grid"),
    outputs=[
        api.Output(
            file=api.FileOutput(
                file_type=api.EncodedFileType.MP4,
                filepath="my-room.mp4",
            )
        )
    ],
    storage=api.StorageConfig(
        s3=api.S3Upload(bucket="my-bucket", region="", access_key="", secret="")
    ),
)
async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_egress(req)

