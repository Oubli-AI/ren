import (
    lksdk "github.com/livekit/server-sdk-go/v2"
)

// Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment
api, err := lksdk.NewLiveKitAPI()
if err != nil {
    // Handle error
}
// Access the connector service via api.Connector()

