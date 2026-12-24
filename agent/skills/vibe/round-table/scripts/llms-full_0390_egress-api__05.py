from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.update_layout(
        api.UpdateLayoutRequest(egress_id=egress_id, layout="grid-light")
    )

