from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_track_egress(
        api.TrackEgressRequest(
            room_name="my-room",
            track_id="TR_XXXXXXXXXXXX",
            websocket_url="wss://my-websocket-server.com",
        )
    )
    egress_id = info.egress_id

