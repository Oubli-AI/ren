std::shared_ptr<livekit::LocalDataTrack> track;
if (auto lp = room->localParticipant().lock()) {
  auto publish_result = lp->publishDataTrack("my_sensor_data");
  if (!publish_result) {
    const auto& error = publish_result.error();
    std::cerr << "Failed to publish data track: code=" << static_cast<std::uint32_t>(error.code)
              << " message=" << error.message << "\n";
    return;
  }

  track = publish_result.value();
}
else
{
  std::cerr << "Failed to get local participant\n";
  return;
}

livekit::DataTrackFrame frame;
frame.payload = std::vector<std::uint8_t>(256, 0xFA);

auto push_result = track->tryPush(frame);
if (!push_result) {
  const auto& error = push_result.error();
  std::cerr << "Failed to push data frame: code=" << static_cast<std::uint32_t>(error.code)
            << " message=" << error.message << "\n";
}

