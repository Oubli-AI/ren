api.room.updateSubscriptions(
    roomName = "myroom",
    identity = "receiving-participant-identity",
    trackSids = listOf("TR_TRACKID"),
    subscribe = true,
).execute()

