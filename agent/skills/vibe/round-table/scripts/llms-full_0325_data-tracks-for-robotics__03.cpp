std::shared_ptr<livekit::LocalDataTrack> track;
if (auto lp = room->localParticipant().lock()) {
  auto publish_result = lp->publishDataTrack("rgb_sensor");
  if (!publish_result) {
    std::cerr << "Failed to publish data track: "
              << publish_result.error().message << "\n";
    return;
  }
  track = publish_result.value();
} else {
  std::cerr << "Failed to get local participant\n";
  return;
}

MyRgbSensor sensor(sensor_config);

// Maintain ~30 FPS publish rate.
const auto period = std::chrono::microseconds(1'000'000 / 30);

while (track->isPublished()) {
  const auto next_push = std::chrono::steady_clock::now() + period;
  const auto reading = sensor.latestReading();

  livekit::DataTrackFrame frame;
  frame.payload = reading.value;  // 3 bytes
  frame.user_timestamp = reading.timestamp;

  track->tryPush(frame);
  std::this_thread::sleep_until(next_push);
}

