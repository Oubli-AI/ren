# portal_token.py
import datetime
import os

from livekit import api
from livekit.protocol.room import RoomConfiguration

ROOM = "portal-quickstart"

def create_token(identity: str) -> str:
    grants = api.VideoGrants(
        room_join=True,
        room=ROOM,
        can_publish=True,
        can_subscribe=True,
        # Required. Robot, Operator, and Observer each set an lk.portal.role
        # attribute on connect. Without this grant, connect fails.
        can_update_own_metadata=True,
    )
    return (
        api.AccessToken(os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"])
        .with_identity(identity)
        .with_grants(grants)
        # Low playout delay bounds reduce teleoperation latency.
        .with_room_config(
            RoomConfiguration(name=ROOM, min_playout_delay=0, max_playout_delay=10)
        )
        .with_ttl(datetime.timedelta(hours=6))
        .to_jwt()
    )

