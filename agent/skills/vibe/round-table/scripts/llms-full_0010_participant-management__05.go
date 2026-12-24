import (
  lksdk "github.com/livekit/server-sdk-go/v2"
  "github.com/livekit/protocol/livekit"
)

api, err := lksdk.NewLiveKitAPI(lksdk.WithURL("https://my.livekit.host"),
  lksdk.WithAPIKey("api-key", "secret"))

