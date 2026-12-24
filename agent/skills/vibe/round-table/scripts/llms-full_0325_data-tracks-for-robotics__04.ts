const track = await room.localParticipant.publishDataTrack({
  name: 'rgb_sensor',
});

const sensor = new MyRgbSensor(sensorConfig);

// Maintain ~30 FPS publish rate.
while (track.isPublished()) {
  await new Promise((resolve) => setTimeout(resolve, 1000 / 30));
  const reading = sensor.latestReading();

  track.tryPush({
    payload: reading.value, // Uint8Array of 3 bytes
    userTimestamp: BigInt(reading.timestamp),
  });
}

