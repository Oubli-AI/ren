room, err := api.Room().CreateRoom(context.Background(), &livekit.CreateRoomRequest{
  Name:            "my-robot",
  MinPlayoutDelay: 0,
  MaxPlayoutDelay: 10,
})

