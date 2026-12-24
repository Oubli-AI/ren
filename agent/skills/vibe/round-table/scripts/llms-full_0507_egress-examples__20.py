from livekit import api

request = api.ParticipantEgressRequest(
    room_name="my-room",
    identity="publisher-to-record",
    screen_share=False,
    advanced=api.EncodingOptions(
        width=1280,
        height=720,
        framerate=30,
        audio_codec=api.AudioCodec.AAC,
        audio_bitrate=128,
        video_codec=api.VideoCodec.H264_HIGH,
        video_bitrate=5000,
        key_frame_interval=2,
    ),
    stream_outputs=[api.StreamOutput(
        protocol=api.StreamProtocol.SRT,
        urls=["srt://my-srt-server:9999"],
    )],
    image_outputs=[api.ImageOutput(
        capture_interval=5,
        width=1280,
        height=720,
        filename_prefix="{room_name}/{publisher_identity}",
        filename_suffix=api.ImageFileSuffix.IMAGE_SUFFIX_TIMESTAMP,
        azure=api.AzureBlobUpload(
            account_name="my-azure-account",
            account_key="my-azure-key",
            container_name="my-azure-container",
        ),
    )],
)
async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_participant_egress(request)

