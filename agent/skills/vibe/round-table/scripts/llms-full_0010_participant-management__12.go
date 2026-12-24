res, err := api.Room().ListParticipants(context.Background(), &livekit.ListParticipantsRequest{
  Room: roomName,
})

