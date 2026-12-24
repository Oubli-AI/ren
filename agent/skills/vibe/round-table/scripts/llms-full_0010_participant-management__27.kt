import livekit.LivekitModels.ParticipantPermission

// Promotes an audience member to a speaker
api.room.updateParticipant(
    roomName = roomName,
    identity = identity,
    participantPermission = ParticipantPermission.newBuilder()
        .setCanSubscribe(true)
        .setCanPublish(true)
        .setCanPublishData(true)
        .build(),
).execute()

// ...and later move them back to audience
api.room.updateParticipant(
    roomName = roomName,
    identity = identity,
    participantPermission = ParticipantPermission.newBuilder()
        .setCanSubscribe(true)
        .setCanPublish(false)
        .setCanPublishData(true)
        .build(),
).execute()

