while let Some(event) = room_events.recv().await {
    let RoomEvent::DataTrackPublished(track) = event else {
        continue;
    };
    if track.info().name() != "rgb_sensor" {
        continue;
    }
    tokio::spawn(async move {
        if let Err(error) = handle_rgb_track(track).await {
            println!("Unable to handle track: {}", error);
        }
    });
}

async fn handle_rgb_track(track: RemoteDataTrack) -> Result<()> {
    let mut subscription = track.subscribe().await?;
    while let Some(frame) = subscription.next().await {
        let rgb: [u8; 3] = frame.payload().as_ref().try_into()
            .context("Unexpected frame format")?;
        let timestamp = frame.user_timestamp()
            .context("Expected timestamp")?;

        println!("Reading @ T{}: {:?}", timestamp, rgb);
        // Example output: "Reading @ T180000: [255, 36, 124]"
    }
    Ok(())
}

