from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.stop_egress(
        api.StopEgressRequest(egress_id=egress_id)
    )

