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

	ctx := context.Background()

	// List every private link in the project.
	links, err := agentClient.ListPrivateLinks(ctx, &livekit.ListPrivateLinksRequest{})
	if err != nil {
		fmt.Println(err)
		return
	}

	// Print the current status of each link.
	for _, link := range links.GetItems() {
		resp, err := agentClient.GetPrivateLinkStatus(ctx, &livekit.GetPrivateLinkStatusRequest{
			PrivateLinkId: link.GetPrivateLinkId(),
		})
		if err != nil {
			// Report the error and continue with the remaining links.
			fmt.Printf("%s (%s): %v\n", link.GetName(), link.GetPrivateLinkId(), err)
			continue
		}
		status := resp.GetValue()
		fmt.Printf("%s (%s): %s %s\n", link.GetName(), link.GetPrivateLinkId(), status.GetStatus(), status.GetReason())
	}
}

