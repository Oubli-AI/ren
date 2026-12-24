import (
	"time"

	"github.com/pion/rtcp"
	"github.com/pion/webrtc/v4"
	"github.com/pion/webrtc/v4/pkg/media"

	lksdk "github.com/livekit/server-sdk-go/v2"
)

codec := webrtc.RTPCodecCapability{
	MimeType:  webrtc.MimeTypeH264,
	ClockRate: 90000,
}

track, err := lksdk.NewLocalSampleTrack(
	codec,
	lksdk.WithRTCPHandler(func(packet rtcp.Packet) {
		switch packet.(type) {
		case *rtcp.PictureLossIndication, *rtcp.FullIntraRequest:
			// Ask your encoder to produce a key frame.
		}
	}),
)
if err != nil {
	return err
}

_, err = room.LocalParticipant.PublishTrack(
	track,
	&lksdk.TrackPublicationOptions{
		Name:        "camera",
		VideoWidth:  1920,
		VideoHeight: 1080,
	},
)
if err != nil {
	return err
}

for {
	// Read one complete access unit from your encoder.
	payload := nextAccessUnit()
	err = track.WriteSample(media.Sample{
		Data:     payload,
		Duration: time.Second / 30,
	}, nil)
	if err != nil {
		return err
	}
}

