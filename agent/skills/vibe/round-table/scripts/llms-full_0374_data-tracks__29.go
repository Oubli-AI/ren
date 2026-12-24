for {
	frame, err := stream.Next(ctx)
	if err != nil {
		break
	}
	if latency, ok := frame.DurationSinceTimestamp(); ok {
		fmt.Printf("Latency: %s\n", latency)
	}
}

