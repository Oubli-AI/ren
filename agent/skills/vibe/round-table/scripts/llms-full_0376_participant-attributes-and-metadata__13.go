_, err := api.Room().UpdateParticipant(context.Background(), &livekit.UpdateParticipantRequest{
  Room:     "roomName",
  Identity: "participantIdentity",
  Metadata: "new metadata",
  Attributes: map[string]string{
    "myKey": "myValue",
  },
})

