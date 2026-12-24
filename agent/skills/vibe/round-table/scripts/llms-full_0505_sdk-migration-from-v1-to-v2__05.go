// legacy v1
alice := room.GetParticipant("PA_8sMkEu4vhz4v")
remoteParticipants := room.GetParticipants()

// new in v2
alice := room.GetParticipantByIdentity("alice")
remoteParticipants := room.GetRemoteParticipants()

