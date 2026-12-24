/* 1️⃣ ParticipantScope provides the ParticipantLocal. */
ParticipantScope(participant = room.localParticipant) {

  /* 2️⃣ rememberParticipantTrackReferences uses the ParticipantLocal to get the participant's tracks. */
  val participantTracks = rememberParticipantTrackReferences()
}

