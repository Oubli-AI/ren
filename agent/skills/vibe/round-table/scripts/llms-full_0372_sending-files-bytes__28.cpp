room.registerByteStreamHandler("my-topic", [](std::shared_ptr<livekit::ByteStreamReader> reader,
                                              const std::string& participant_identity) {
  std::thread([reader = std::move(reader), participant_identity] {
    const auto& info = reader->info();
    std::vector<std::uint8_t> data;
    std::vector<std::uint8_t> chunk;

    while (reader->readNext(chunk)) {
      data.insert(data.end(), chunk.begin(), chunk.end());
    }

    std::cout << "File " << info.name << " received from " << participant_identity << "\n"
              << "  Topic: " << info.topic << "\n"
              << "  ID: " << info.stream_id << "\n"
              << "  Size: " << data.size() << "\n";
  }).detach();
});

