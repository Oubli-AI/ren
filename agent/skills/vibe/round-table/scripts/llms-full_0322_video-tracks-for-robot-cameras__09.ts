import { RoomEvent, TrackKind, VideoStream } from '@livekit/rtc-node';

room.on(RoomEvent.TrackSubscribed, async (track) => {
  if (track.kind !== TrackKind.KIND_VIDEO) {
    return;
  }
  if (track.name !== 'front_camera') {
    return;
  }

  const stream = new VideoStream(track);
  for await (const event of stream) {
    // Render the frame, run inference, or save it.
    // The pixels are in event.frame.data.
    const frame = event.frame;
    console.log(`${frame.width}x${frame.height}`);
  }
});

