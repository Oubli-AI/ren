import lksdk "github.com/livekit/server-sdk-go/v2"

req := &livekit.RoomCompositeEgressRequest{
  RoomName:      "my-room-to-record",
  Layout:        "speaker",
  AudioOnly:     false,
  CustomBaseUrl: "https://my-custom-template.com",
  Options: &livekit.RoomCompositeEgressRequest_Preset{
    Preset: livekit.EncodingOptionsPreset_PORTRAIT_H264_1080P_30,
  },
}
req.SegmentOutputs = []*livekit.SegmentedFileOutput{
  {
    FilenamePrefix:   "my-output",
    PlaylistName:     "my-output.m3u8",
    LivePlaylistName: "my-output-live.m3u8",
    SegmentDuration:  2,
    Output: &livekit.SegmentedFileOutput_S3{
      S3: &livekit.S3Upload{
        AccessKey:      "",
        Secret:         "",
        Endpoint:       "",
        Bucket:         "",
        ForcePathStyle: true,
      },
    },
  },
}
api, err := lksdk.NewLiveKitAPI()
res, err := api.Egress().StartRoomCompositeEgress(context.Background(), req)

