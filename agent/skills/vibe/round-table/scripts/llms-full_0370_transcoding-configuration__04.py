from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.ingress.create_ingress(
        api.CreateIngressRequest(
            input_type=api.IngressInput.RTMP_INPUT,
            name="my-ingress",
            room_name="my-room",
            participant_identity="my-participant",
            participant_name="My Participant",
            video=api.IngressVideoOptions(
                source=api.TrackSource.SCREEN_SHARE,
                preset=api.IngressVideoEncodingPreset.H264_1080P_30FPS_3_LAYERS,
            ),
            audio=api.IngressAudioOptions(
                source=api.TrackSource.SCREEN_SHARE_AUDIO,
                preset=api.IngressAudioEncodingPreset.OPUS_MONO_64KBS,
            ),
        )
    )
    print(info.ingress_id)

