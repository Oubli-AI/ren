
auto lp = room->localParticipant().lock();
if (!lp) {
  std::cerr << "Failed to get local participant\n";
  return;
}
livekit::TextStreamWriter writer(*lp, /* topic= */ "my-topic");

// release to reduce unneeded scope
lp.reset();

std::cout << "Opened text stream with ID: " << writer.info().stream_id << "\n";

const std::vector<std::string> text_chunks = {"Lorem ", "ipsum ", "dolor ", "sit ", "amet..."};
for (const auto& chunk : text_chunks) {
  writer.write(chunk);
}

writer.close();

std::cout << "Closed text stream with ID: " << writer.info().stream_id << "\n";

