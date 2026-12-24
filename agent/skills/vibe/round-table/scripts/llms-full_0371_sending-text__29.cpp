room->registerTextStreamHandler("my-topic", [](std::shared_ptr<livekit::TextStreamReader> reader,
                                              const std::string& participant_identity) {
  std::thread([reader = std::move(reader), participant_identity] {
    const auto& info = reader->info();
    std::cout << "Text stream received from " << participant_identity << "\n  Topic: " << info.topic
              << "\n  Timestamp: " << info.timestamp << "\n  ID: " << info.stream_id << "\n";

    const std::string text = reader->readAll();
    std::cout << "Received text: " << text << "\n";
  }).detach();
});

