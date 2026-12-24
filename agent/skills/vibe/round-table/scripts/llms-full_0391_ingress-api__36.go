import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
deleteRequest := &livekit.DeleteIngressRequest{
    IngressId: "ingress-id",
}

info, err := api.Ingress().DeleteIngress(context.Background(), deleteRequest)

