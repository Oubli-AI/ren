stream, err := track.Subscribe(ctx)
if err != nil {
	return err
}
defer stream.Close()

for {
	frame, err := stream.Next(ctx)
	if err != nil {
		break
	}
	fmt.Printf("Received frame: %v\n", frame.Payload)
}

