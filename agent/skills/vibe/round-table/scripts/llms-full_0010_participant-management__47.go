res, err := api.Room().ForwardParticipant(context.Background(), &livekit.ForwardParticipantRequest{
  Room:            roomName,
  Identity:        identity,
  DestinationRoom: destinationRoom,
})

