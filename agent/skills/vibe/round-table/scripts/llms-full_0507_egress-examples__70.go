import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StartEgress(ctx, &livekit.StartEgressRequest{
    RoomName: "my-room",
    Source: &livekit.StartEgressRequest_Media{
        Media: &livekit.MediaSource{
            Video: &livekit.MediaSource_VideoTrackId{VideoTrackId: "TR_VIDEO_TRACK_ID"},
        },
    },
    Encoding: &livekit.StartEgressRequest_Preset{
        Preset: livekit.EncodingOptionsPreset_PASSTHROUGH,
    },
    Outputs: []*livekit.Output{{
        Config: &livekit.Output_File{
            File: &livekit.FileOutput{Filepath: "my-track"},
        },
    }},
    Storage: &livekit.StorageConfig{
        Provider: &livekit.StorageConfig_S3{
            S3: &livekit.S3Upload{Bucket: "my-bucket"},
        },
    },
})

