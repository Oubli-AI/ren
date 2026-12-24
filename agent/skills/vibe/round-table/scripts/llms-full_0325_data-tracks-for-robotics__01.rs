let track = room
    .local_participant()
    .publish_data_track("rgb_sensor").await?;

let sensor = MyRgbSensor::new(sensor_config)?;

// Maintain ~30 FPS publish rate. Using tokio:
let mut interval = time::interval(Duration::from_secs_f64(1.0 / 30.0));
interval.set_missed_tick_behavior(MissedTickBehavior::Skip);

while track.is_published() {
    interval.tick().await;
    let reading = sensor.latest_reading();

    let frame = DataTrackFrame::new(reading.value.into()) // [u8; 3]
        .with_user_timestamp(reading.timestamp);

    track.try_push(frame).ok();
}

