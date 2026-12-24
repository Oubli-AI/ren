import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
listRequest := &livekit.ListIngressRequest{
    RoomName: "my-room", // Optional parameter to restrict the list to only one room. Leave empty to list all Ingress.
}

infoArray, err := api.Ingress().ListIngress(context.Background(), listRequest)

