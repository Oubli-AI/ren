from livekit.api import UpdateParticipantRequest

await lkapi.room.update_participant(UpdateParticipantRequest(
    room="roomName",
    identity="participantIdentity",
    metadata="new metadata",
    attributes={
        "myKey": "myValue",
    },
))

