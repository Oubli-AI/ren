func createAgentDispatch() {
	api, err := lksdk.NewLiveKitAPI()
	if err != nil {
		panic(err)
	}

	req := &livekit.CreateAgentDispatchRequest{
		Room:      "my-room",
		AgentName: "test-agent",
		Metadata:  "{\"user_id\": \"12345\"}",
		// Deployment: "staging", // Optional; empty = production
	}
	dispatch, err := api.AgentDispatch().CreateDispatch(context.Background(), req)
	if err != nil {
		panic(err)
	}
	fmt.Printf("Dispatch created: %v\n", dispatch)
}

