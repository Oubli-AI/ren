track, err := room.LocalParticipant.PublishDataTrack(
	ctx,
	"rgb_sensor",
)
if err != nil {
	return err
}

sensor := NewMyRgbSensor(sensorConfig)

// Maintain ~30 FPS publish rate.
ticker := time.NewTicker(time.Second / 30)
defer ticker.Stop()

for track.IsPublished() {
	<-ticker.C
	reading := sensor.LatestReading()

	frame := datatrack.Frame{
		Payload:       reading.Value, // 3 bytes
		UserTimestamp: &reading.Timestamp,
	}
	if err := track.TryPush(frame); err != nil {
		log.Printf("Unable to push frame: %v", err)
	}
}

