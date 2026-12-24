import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
res, err := api.Egress().ListEgress(ctx, &livekit.ListEgressRequest{})

