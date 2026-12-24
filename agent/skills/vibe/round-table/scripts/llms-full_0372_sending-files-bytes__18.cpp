if (auto lp = room->localParticipant().lock()) {
  livekit::ByteStreamWriter writer(
    *lp,
    /* name= */ "my-byte-stream",
    /* topic= */ "my-topic"
  );

  std::cout << "Opened byte stream with ID: " << writer.info().stream_id << "\n";

  const std::vector<std::vector<std::uint8_t>> data_chunks = {
      {0x00, 0x01},
      {0x02, 0x03},
  };
  for (const auto& chunk : data_chunks) {
    writer.write(chunk);
  }

  writer.close();
  std::cout << "Closed byte stream with ID: " << writer.info().stream_id << "\n";
}

