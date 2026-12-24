import lksdk "github.com/livekit/server-sdk-go/v2"

req := &livekit.ParticipantEgressRequest{
  RoomName:    "my-room",
  Identity:    "participant-to-record",
  ScreenShare: false,
  Options: &livekit.ParticipantEgressRequest_Advanced{
    Advanced: &livekit.EncodingOptions{
      Width:            1280,
      Height:           720,
      Framerate:        30,
      AudioCodec:       livekit.AudioCodec_AAC,
      AudioBitrate:     128,
      VideoCodec:       livekit.VideoCodec_H264_HIGH,
      VideoBitrate:     5000,
      KeyFrameInterval: 2,
    },
  },
  StreamOutputs: []*livekit.StreamOutput{{
    Protocol: livekit.StreamProtocol_SRT,
    Urls:     []string{"srt://my-srt-host:9999"},
  }},
  ImageOutputs: []*livekit.ImageOutput{{
    CaptureInterval: 5,
    Width:           1280,
    Height:          720,
    FilenamePrefix:  "{room_name}/{publisher_identity}",
    FilenameSuffix:  livekit.ImageFileSuffix_IMAGE_SUFFIX_TIMESTAMP,
    DisableManifest: true,
    Output: &livekit.ImageOutput_Azure{
      Azure: &livekit.AzureBlobUpload{
        AccountName:   "my-account-name",
        AccountKey:    "my-account-key",
        ContainerName: "my-container",
      },
    },
  }},
}
api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StartParticipantEgress(context.Background(), req)

