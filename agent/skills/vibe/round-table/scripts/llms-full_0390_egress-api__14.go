import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()

streamRequest := &livekit.RoomCompositeEgressRequest{
    RoomName: "my-room",
    Layout:   "speaker",
    StreamOutputs: []*livekit.StreamOutput{{
        Protocol: livekit.StreamProtocol_RTMP,
        Urls:     []string{"rtmp://live.twitch.tv/app/<stream-key>"},
    }},
}

info, err := api.Egress().StartRoomCompositeEgress(ctx, streamRequest)
streamEgressID := info.EgressId

info, err = api.Egress().UpdateStream(ctx, &livekit.UpdateStreamRequest{
    EgressId:      streamEgressID,
    AddOutputUrls: []string{"rtmp://a.rtmp.youtube.com/live2/stream-key"},
})

