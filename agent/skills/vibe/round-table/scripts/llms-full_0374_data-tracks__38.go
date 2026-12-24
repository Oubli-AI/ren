roomCallback := &lksdk.RoomCallback{
	ParticipantCallback: lksdk.ParticipantCallback{
		OnDataTrackPublished: func(
			track *datatrack.RemoteTrack,
			_ *lksdk.RemoteParticipant,
		) {
			fmt.Printf(
				"%s published %q\n",
				track.PublisherIdentity(),
				track.Info().Name,
			)
		},
		OnDataTrackUnpublished: func(
			track *datatrack.RemoteTrack,
			_ *lksdk.RemoteParticipant,
		) {
			fmt.Println(
				"Data track",
				track.Info().SID,
				"was unpublished",
			)
		},
	},
}

// Pass roomCallback to lksdk.ConnectToRoom.

