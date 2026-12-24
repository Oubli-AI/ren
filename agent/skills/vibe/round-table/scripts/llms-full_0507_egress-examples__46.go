import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StartEgress(ctx, &livekit.StartEgressRequest{
    RoomName: "my-room",
    Source: &livekit.StartEgressRequest_Template{
        Template: &livekit.TemplateSource{Layout: "grid"},
    },
    Outputs: []*livekit.Output{{
        Config: &livekit.Output_File{
            File: &livekit.FileOutput{
                FileType: livekit.EncodedFileType_MP4,
                Filepath: "my-room.mp4",
            },
        },
    }},
    Storage: &livekit.StorageConfig{
        Provider: &livekit.StorageConfig_S3{
            S3: &livekit.S3Upload{Bucket: "my-bucket"},
        },
    },
})

