from livekit import api

async with api.LiveKitAPI() as lkapi:
    # non-specified fields are left unchanged
    info = await lkapi.ingress.update_ingress(
        api.UpdateIngressRequest(
            ingress_id="ingress-id",
            name="my-other-ingress",
            room_name="my-other-room",
            participant_identity="my-other-participant",
            participant_name="My Other Participant",
        )
    )

