class TrackDelegate : public livekit::RoomDelegate {
public:
  void onTrackSubscribed(livekit::Room&, const livekit::TrackSubscribedEvent& event) override {
    if (event.track == nullptr || event.publication == nullptr || event.participant == nullptr) {
      return;
    }

    std::cout << "Subscribed to " << event.publication->name() << " from " << event.participant->identity() << "\n";
  }
};

TrackDelegate delegate;
room.setDelegate(&delegate);

