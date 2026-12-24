// Conform to ParticipantDelegate (or RoomDelegate for the room-wide variant)
func participant(_ participant: Participant, didUpdateConnectionQuality connectionQuality: ConnectionQuality) {
    if connectionQuality == .lost {
        print("\(participant.identity?.stringValue ?? "") lost connection")
    }
}

// Read the current value at any time
let quality = room.localParticipant.connectionQuality

