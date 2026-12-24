data, err := json.Marshal(values)
_, err = api.Room().UpdateParticipant(context.Background(), &livekit.UpdateParticipantRequest{
  Room:     roomName,
  Identity: identity,
  Metadata: string(data),
})

