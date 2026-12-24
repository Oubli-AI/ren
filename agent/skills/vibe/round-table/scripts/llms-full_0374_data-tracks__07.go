track, err := room.LocalParticipant.PublishDataTrack(
	ctx,
	"my_sensor_data",
)
if err != nil {
	return err
}

payload := bytes.Repeat([]byte{0xFA}, 256)
frame := datatrack.Frame{Payload: payload}
if err := track.TryPush(frame); err != nil {
	return err
}

