livekit::DataTrackStream::Options options;
options.buffer_size = 64;

auto sub_result = track->subscribe(options);
if (!sub_result) {
  const auto& error = sub_result.error();
  std::cerr << "Subscribe failed: code=" << static_cast<std::uint32_t>(error.code) << " message=" << error.message
            << "\n";
  return;
}

std::shared_ptr<livekit::DataTrackStream> stream = sub_result.value();

