// Collect room events
launch {
    room.events.collect { event ->
        if (event is RoomEvent.ConnectionQualityChanged) {
            if (event.quality == ConnectionQuality.LOST) {
                Log.d("LiveKit", "${event.participant.identity} lost connection")
            }
        }
    }
}

// Read the current value at any time
val quality = room.localParticipant.connectionQuality

