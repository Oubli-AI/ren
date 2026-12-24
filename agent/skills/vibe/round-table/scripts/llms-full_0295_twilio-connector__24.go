room.Callback.OnParticipantConnected(func(participant *lksdk.RemoteParticipant) {
    log.Printf("Twilio participant connected: %s", participant.Identity())
})

room.Callback.OnParticipantDisconnected(func(participant *lksdk.RemoteParticipant) {
    log.Printf("Twilio participant disconnected: %s", participant.Identity())
})

