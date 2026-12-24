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

	resp, err := agentClient.GetPrivateLinkStatus(context.Background(), &livekit.GetPrivateLinkStatusRequest{
		PrivateLinkId: "<PRIVATE_LINK_ID>",
	})
	if err != nil {
		fmt.Println(err)
		return
	}

	// Print the status, its last update time, and the reason for it.
	status := resp.GetValue()
	fmt.Println("Status:", status.GetStatus())
	fmt.Println("Updated at:", status.GetUpdatedAt().AsTime())
	fmt.Println("Reason:", status.GetReason())
}

