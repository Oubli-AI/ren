_, err := api.Room().UpdateSubscriptions(context.Background(), &livekit.UpdateSubscriptionsRequest{
  Room:      "myroom",
  Identity:  "receiving-participant-identity",
  TrackSids: []string{"TR_TRACKID"},
  Subscribe: true,
})

