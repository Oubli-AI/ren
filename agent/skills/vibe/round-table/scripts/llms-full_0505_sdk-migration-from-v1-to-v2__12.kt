// v1
room.localParticipant.publishData(
  data = msg,
  destination = listOf(participantSid)
)

// v2
room.localParticipant.publishData(
  data = msg,
  identities = listOf(Participant.Identity(identity))
)

