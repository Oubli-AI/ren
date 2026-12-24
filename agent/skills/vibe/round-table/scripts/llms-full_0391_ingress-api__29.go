import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
updateRequest := &livekit.UpdateIngressRequest{
    IngressId:           "ingressID", // required parameter indicating what Ingress to update
    Name:                "my-other-ingress",
    RoomName:            "my-other-room",
    ParticipantIdentity: "my-other-participant",
    ParticipantName:     "My Other Participant",
}

info, err := api.Ingress().UpdateIngress(context.Background(), updateRequest)

