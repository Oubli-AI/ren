import lksdk "github.com/livekit/server-sdk-go/v2"

credentialsJson, err := os.ReadFile("/path/to/credentials.json")
if err != nil {
  panic(err.Error())
}
req := &livekit.WebEgressRequest{
  Url:       "https://my-website.com",
  AudioOnly: false,
  Options: &livekit.WebEgressRequest_Preset{
    Preset: livekit.EncodingOptionsPreset_PORTRAIT_H264_1080P_30,
  },
}
req.FileOutputs = []*livekit.EncodedFileOutput{
  {
    Filepath: "myfile.mp4",
    Output: &livekit.EncodedFileOutput_Gcp{
      Gcp: &livekit.GCPUpload{
        Credentials: string(credentialsJson),
        Bucket:      "my-bucket",
      },
    },
  },
}
req.StreamOutputs = []*livekit.StreamOutput{
  {
    Protocol: livekit.StreamProtocol_RTMP,
    Urls:     []string{"rtmp://myserver.com/live/stream-key"},
  },
}
api, err := lksdk.NewLiveKitAPI()
res, err := api.Egress().StartWebEgress(context.Background(), req)

