import lksdk "github.com/livekit/server-sdk-go/v2"

req := &livekit.TrackEgressRequest{
  RoomName: "my-room",
  TrackId:  "TR_TRACK_ID",
  Output: &livekit.TrackEgressRequest_File{
    File: &livekit.DirectFileOutput{
      Filepath: "{room_name}/{track_id}",
      Output: &livekit.DirectFileOutput_Azure{
        Azure: &livekit.AzureBlobUpload{
          AccountName:   "",
          AccountKey:    "",
          ContainerName: "",
        },
      },
    },
  },
}
api, err := lksdk.NewLiveKitAPI()
info, err := api.Egress().StartTrackEgress(context.Background(), req)

