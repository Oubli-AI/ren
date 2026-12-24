std::ifstream file("path/to/file.jpg", std::ios::binary);
std::vector<std::uint8_t> data((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());

if (auto lp = room->localParticipant().lock()) {
  livekit::ByteStreamWriter writer(
    *lp,
    /* name= */ "file.jpg",
    /* topic= */ "my-topic",
    /* attributes= */ {},
    /* stream_id= */ "",
    /* total_size= */ data.size(),
    /* mime_type= */ "image/jpeg"
  );
  writer.write(data);
  writer.close();

  std::cout << "Sent file with stream ID: " << writer.info().stream_id << "\n";
}

