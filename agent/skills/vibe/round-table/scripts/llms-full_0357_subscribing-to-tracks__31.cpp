class SpeakerDelegate : public livekit::RoomDelegate {
public:
  void onActiveSpeakersChanged(livekit::Room&, const livekit::ActiveSpeakersChangedEvent& event) override {
    for (const auto* speaker : event.speakers) {
      std::cout << speaker->identity() << " is speaking\n";
    }
  }
};

SpeakerDelegate delegate;
room.setDelegate(&delegate);

