handleRGBTrack := func(
	ctx context.Context,
	track *datatrack.RemoteTrack,
) {
	stream, err := track.Subscribe(ctx)
	if err != nil {
		log.Printf("Unable to subscribe to track: %v", err)
		return
	}
	defer stream.Close()

	for {
		frame, err := stream.Next(ctx)
		if err != nil {
			return
		}
		if len(frame.Payload) != 3 ||
			frame.UserTimestamp == nil {
			log.Print("Unexpected frame format")
			continue
		}

		fmt.Printf("Reading @ T%d: [%d, %d, %d]\n",
			*frame.UserTimestamp,
			frame.Payload[0],
			frame.Payload[1],
			frame.Payload[2],
		)
		// Example output: "Reading @ T180000: [255, 36, 124]"
	}
}

roomCallback := &lksdk.RoomCallback{
	ParticipantCallback: lksdk.ParticipantCallback{
		OnDataTrackPublished: func(
			track *datatrack.RemoteTrack,
			_ *lksdk.RemoteParticipant,
		) {
			if track.Info().Name != "rgb_sensor" {
				return
			}
			go handleRGBTrack(ctx, track)
		},
	},
}

// Pass roomCallback to lksdk.ConnectToRoom.

