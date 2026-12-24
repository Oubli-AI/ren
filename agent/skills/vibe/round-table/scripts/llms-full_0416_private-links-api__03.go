package main

import (
	"fmt"
	"os"
	"time"

	"github.com/livekit/protocol/auth"
)

func main() {
	token, err := auth.NewAccessToken(os.Getenv("LIVEKIT_API_KEY"), os.Getenv("LIVEKIT_API_SECRET")).
		SetAgentGrant(&auth.AgentGrant{Admin: true}).
		SetValidFor(5 * time.Minute).
		ToJWT()
	if err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println(token)
}

