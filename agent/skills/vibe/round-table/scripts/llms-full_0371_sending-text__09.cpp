const std::string text = "Lorem ipsum dolor sit amet...";
auto lp = room->localParticipant().lock();
if (!lp) {
  std::cerr << "Failed to get local participant\n";
  return;
}
livekit::TextStreamWriter writer(*lp, /* topic= */ "my-topic");

// release to reduce unneeded scope
lp.reset();

writer.write(text);
writer.close();

std::cout << "Sent text with stream ID: " << writer.info().stream_id << "\n";

