import "errors"

_, err := api.Room().CreateRoom(context.Background(), &livekit.CreateRoomRequest{Name: "myroom"})
var serverErr lksdk.ServerError
if errors.As(err, &serverErr) {
  fmt.Println(serverErr.Code(), serverErr.Msg())
}

