from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.ingress.create_ingress(
        api.CreateIngressRequest(
            input_type=api.IngressInput.RTMP_INPUT,
            name="my-ingress",
            room_name="my-room",
            participant_identity="my-participant",
            participant_name="My Participant",
            enable_transcoding=True,
            video=api.IngressVideoOptions(
                name="my-video",
                source=api.TrackSource.CAMERA,
                options=api.IngressVideoEncodingOptions(
                    video_codec=api.VideoCodec.H264_BASELINE,
                    frame_rate=30,
                    layers=[
                        api.VideoLayer(
                            quality=api.VideoQuality.HIGH,
                            width=1920,
                            height=1080,
                            bitrate=4_500_000,
                        ),
                    ],
                ),
            ),
            audio=api.IngressAudioOptions(
                name="my-audio",
                source=api.TrackSource.MICROPHONE,
                options=api.IngressAudioEncodingOptions(
                    audio_codec=api.AudioCodec.OPUS,
                    bitrate=64_000,
                    channels=1,
                ),
            ),
        )
    )
    print(info.ingress_id)

