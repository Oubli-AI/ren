from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.ingress.delete_ingress(
        api.DeleteIngressRequest(ingress_id="ingress-id")
    )

