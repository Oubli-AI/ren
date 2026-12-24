class DataDelegate : public livekit::RoomDelegate {
public:
  void onUserPacketReceived(livekit::Room&, const livekit::UserDataPacketEvent& event) override {
    std::string payload(event.data.begin(), event.data.end());
    std::cout << "Received data on topic " << event.topic << ": " << payload << "\n";
  }
};

DataDelegate delegate;
room.setDelegate(&delegate);

std::string message = R"({"some":"data"})";
std::vector<std::uint8_t> data(message.begin(), message.end());

if (auto lp = room->localParticipant().lock()) {

  // Publish lossy data to the entire room.
  lp->publishData(data, /* reliable= */ false);

  // Publish reliable data to a set of participants.
  lp->publishData(data,
                  /* reliable= */ true,
                  /* destination_identities= */ {"alice", "bob"},
                  /* topic= */ "topic1");
}
else
{
  std::cerr << "Failed to get local participant\n";
  return;
}

