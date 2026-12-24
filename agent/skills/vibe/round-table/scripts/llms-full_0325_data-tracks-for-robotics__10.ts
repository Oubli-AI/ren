import { RoomEvent } from 'livekit-client';

room.on(RoomEvent.DataTrackPublished, async (track) => {
  if (track.info.name !== 'rgb_sensor') {
    return;
  }

  const stream = track.subscribe();
  for await (const frame of stream) {
    if (frame.payload.length !== 3 || !frame.userTimestamp) {
      console.error('Unexpected frame format');
      continue;
    }
    const rgb = Array.from(frame.payload);

    console.log(`Reading @ T${frame.userTimestamp}: [${rgb}]`);
    // Example output: "Reading @ T180000: [255,36,124]"
  }
});

