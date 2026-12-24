_, err := api.Room().DeleteRoom(context.Background(), &livekit.DeleteRoomRequest{
  Room: "myroom",
})

