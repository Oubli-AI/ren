class SubscriptionDelegate : public livekit::RoomDelegate {
public:
  void onTrackPublished(livekit::Room&, const livekit::TrackPublishedEvent& event) override {
    if (event.publication != nullptr) {
      event.publication->setSubscribed(true);
    }
  }
};

livekit::RoomOptions options;
options.auto_subscribe = false;

livekit::Room room;
SubscriptionDelegate delegate;
room.setDelegate(&delegate);
room.connect(ws_url, token, options);

// Also subscribe to tracks published before participant joined.
for (const auto& weak_participant : room.remoteParticipants()) {
  if (auto participant = weak_participant.lock()) {
    for (const auto& [sid, publication] : participant->trackPublications()) {
      publication->setSubscribed(true);
    }
  }
  else
  {
    std::cerr << "Failed to get remote participant\n";
    return;
  }
}

