frame := datatrack.Frame{
	Payload:       sensorData,
	UserTimestamp: datatrack.UserTimestampNow(),
}
if err := track.TryPush(frame); err != nil {
	return err
}

