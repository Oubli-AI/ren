package main

import (
	"context"
	"fmt"
	"os"

	"github.com/livekit/protocol/livekit"
	"github.com/livekit/server-sdk-go/v2/pkg/cloudagents"
)

func main() {
	// Authenticate with your LiveKit Cloud project URL, API key, and API secret.
	agentClient, err := cloudagents.New(cloudagents.WithProject(
		os.Getenv("LIVEKIT_URL"),
		os.Getenv("LIVEKIT_API_KEY"),
		os.Getenv("LIVEKIT_API_SECRET"),
	))
	if err != nil {
		fmt.Println(err)
		return
	}

	privateLinkID := "<PRIVATE_LINK_ID>"

	_, err = agentClient.DestroyPrivateLink(context.Background(), &livekit.DestroyPrivateLinkRequest{
		PrivateLinkId: privateLinkID,
	})
	if err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println("Deleted private link", privateLinkID)
}

