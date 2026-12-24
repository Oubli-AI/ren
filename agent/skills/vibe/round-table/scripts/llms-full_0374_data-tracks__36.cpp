class DataTrackRoomDelegate : public livekit::RoomDelegate {
public:
  void onDataTrackPublished(livekit::Room&, const livekit::DataTrackPublishedEvent& event) override {
    std::cout << event.track->publisherIdentity() << " published '" << event.track->info().name << "'\n";
  }

  void onDataTrackUnpublished(livekit::Room&, const livekit::DataTrackUnpublishedEvent& event) override {
    std::cout << "Data track " << event.sid << " was unpublished\n";
  }
};

DataTrackRoomDelegate delegate;
room->setDelegate(&delegate);

