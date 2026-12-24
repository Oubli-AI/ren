import lksdk "github.com/livekit/server-sdk-go/v2"

api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StartEgress(ctx, &livekit.StartEgressRequest{
    RoomName: "my-room",
    Source: &livekit.StartEgressRequest_Media{
        Media: &livekit.MediaSource{
            Audio: &livekit.AudioConfig{
                Routes: []*livekit.AudioRoute{
                    {
                        Match:   &livekit.AudioRoute_ParticipantKind{ParticipantKind: livekit.ParticipantInfo_AGENT},
                        Channel: livekit.AudioChannel_AUDIO_CHANNEL_LEFT,
                    },
                    {
                        Match:   &livekit.AudioRoute_ParticipantKind{ParticipantKind: livekit.ParticipantInfo_STANDARD},
                        Channel: livekit.AudioChannel_AUDIO_CHANNEL_RIGHT,
                    },
                },
            },
        },
    },
    Outputs: []*livekit.Output{{
        Config: &livekit.Output_File{
            File: &livekit.FileOutput{
                FileType: livekit.EncodedFileType_OGG,
                Filepath: "conversation.ogg",
            },
        },
    }},
    Storage: &livekit.StorageConfig{
        Provider: &livekit.StorageConfig_S3{
            S3: &livekit.S3Upload{Bucket: "my-bucket"},
        },
    },
})

