import lksdk "github.com/livekit/server-sdk-go/v2"

req := &livekit.TrackCompositeEgressRequest{
  RoomName:     "my-room",
  VideoTrackId: "TR_VIDEO_TRACK_ID",
  AudioTrackId: "TR_AUDIO_TRACK_ID",
  Options: &livekit.TrackCompositeEgressRequest_Preset{
    Preset: livekit.EncodingOptionsPreset_H264_720P_30,
  },
  SegmentOutputs: []*livekit.SegmentedFileOutput{{
    FilenamePrefix:  "my-output",
    PlaylistName:    "my-output.m3u8",
    SegmentDuration: 2,
    Output: &livekit.SegmentedFileOutput_S3{
      S3: &livekit.S3Upload{
        AccessKey:      "",
        Secret:         "",
        Endpoint:       "",
        Bucket:         "",
        ForcePathStyle: true,
      },
    },
  }},
  // a placeholder RTMP output is needed to ensure stream urls can be added to it later
  StreamOutputs: []*livekit.StreamOutput{{
    Protocol: livekit.StreamProtocol_RTMP,
    Urls:     []string{},
  }},
}
api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StartTrackCompositeEgress(context.Background(), req)

// add new output URL to the stream
api.Egress().UpdateStream(context.Background(), &livekit.UpdateStreamRequest{
  EgressId:      info.EgressId,
  AddOutputUrls: []string{"rtmp://new-server.com/live/stream-key"},
})

// remove an output URL from the stream
api.Egress().UpdateStream(context.Background(), &livekit.UpdateStreamRequest{
  EgressId:         info.EgressId,
  RemoveOutputUrls: []string{"rtmp://new-server.com/live/stream-key"},
})

