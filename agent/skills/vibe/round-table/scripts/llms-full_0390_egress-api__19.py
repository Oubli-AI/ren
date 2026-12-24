from livekit import api

async with api.LiveKitAPI() as lkapi:
    res = await lkapi.egress.list_egress(api.ListEgressRequest())

