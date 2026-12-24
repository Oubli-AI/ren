res, err := api.Room().MoveParticipant(context.Background(), &livekit.MoveParticipantRequest{
  Room:            roomName,
  Identity:        identity,
  DestinationRoom: destinationRoom,
})

