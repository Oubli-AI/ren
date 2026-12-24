import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StartEgress(ctx, &livekit.StartEgressRequest{
    Source: &livekit.StartEgressRequest_Web{
        Web: &livekit.WebSource{
            Url:              "https://my-page.com/scene",
            AwaitStartSignal: true,
        },
    },
    Outputs: []*livekit.Output{{
        Config: &livekit.Output_Stream{
            Stream: &livekit.StreamOutput{
                Protocol: livekit.StreamProtocol_RTMP,
                Urls:     []string{"rtmps://live.example.com/live/stream-key"},
            },
        },
    }},
})

