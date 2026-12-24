// legacy v1 publishing
localParticipant.PublishDataPacket(payloadBytes, livekit.DataPacket_RELIABLE, nil)
// legacy v1 receiving
cb := lksdk.NewRoomCallback()
cb.OnDataReceived = func(data []byte, rp *lksdk.RemoteParticipant) {
}
room := lksdk.CreateRoom(cb)

// v2 publishing
localParticipant.PublishDataPacket(lksdk.UserData(payloadBytes),
    lksdk.WithDataPublishReliable(true),
    lksdk.WithDataPublishTopic("topic"),
    lksdk.WithDataPublishDestination([]string{"alice", "bob"}),
)
// v2 receiving
cb := lksdk.NewRoomCallback()
cb.OnDataReceived = func(data []byte, params lksdk.DataReceiveParams) {
}
room := lksdk.NewRoom(cb)

