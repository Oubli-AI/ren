from livekit.api import UpdateSubscriptionsRequest

await lkapi.room.update_subscriptions(UpdateSubscriptionsRequest(
    room="myroom",
    identity="receiving-participant-identity",
    track_sids=["TR_TRACKID"],
    subscribe=True,
))

