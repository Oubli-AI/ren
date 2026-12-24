from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.ingress.create_ingress(
        api.CreateIngressRequest(
            input_type=api.IngressInput.RTMP_INPUT,  # or api.IngressInput.WHIP_INPUT
            name="my-ingress",
            room_name="my-room",
            participant_identity="my-participant",
            participant_name="My Participant",
            # Transcode the input stream. Can only be false for WHIP.
            enable_transcoding=True,
        )
    )
    print(info.ingress_id)

