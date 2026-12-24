// Promotes an audience member to a speaker
res, err := api.Room().UpdateParticipant(context.Background(), &livekit.UpdateParticipantRequest{
  Room:     roomName,
  Identity: identity,
  Permission: &livekit.ParticipantPermission{
    CanSubscribe:   true,
    CanPublish:     true,
    CanPublishData: true,
  },
})

// ...and later revokes their publishing permissions as speaker
res, err = api.Room().UpdateParticipant(context.Background(), &livekit.UpdateParticipantRequest{
  Room:     roomName,
  Identity: identity,
  Permission: &livekit.ParticipantPermission{
    CanSubscribe:   true,
    CanPublish:     false,
    CanPublishData: true,
  },
})

