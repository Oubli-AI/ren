api, err := lksdk.NewLiveKitAPI()
if err != nil {
  panic(err)
}

trackRequest := &livekit.TrackEgressRequest{
  RoomName: "my-room",
  TrackId:  "TR_XXXXXXXXXXXX",
  Output: &livekit.TrackEgressRequest_WebsocketUrl{
    WebsocketUrl: "wss://my-websocket-server.com",
  },
}

info, err := api.Egress().StartTrackEgress(ctx, trackRequest)
egressID := info.EgressId

