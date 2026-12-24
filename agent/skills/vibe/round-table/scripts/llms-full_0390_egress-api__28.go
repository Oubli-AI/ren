import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StopEgress(ctx, &livekit.StopEgressRequest{
    EgressId: egressID,
})

