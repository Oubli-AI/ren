from livekit import api
import os

token = api.AccessToken(os.environ['LIVEKIT_API_KEY'],
                        os.environ['LIVEKIT_API_SECRET']) \
    .with_identity("participant-identity") \
    .with_grants(api.VideoGrants(
        room_join=True,
        room="my-room",
        can_subscribe=True,
        can_publish=False,
        can_publish_data=False)).to_jwt()

