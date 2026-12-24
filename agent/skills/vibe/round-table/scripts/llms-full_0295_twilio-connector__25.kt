room.listener = object : RoomListener {
    override fun onParticipantConnected(room: Room, participant: RemoteParticipant) {
        println("Twilio participant connected: ${participant.identity}")
    }

    override fun onParticipantDisconnected(room: Room, participant: RemoteParticipant) {
        println("Twilio participant disconnected: ${participant.identity}")
    }
}

