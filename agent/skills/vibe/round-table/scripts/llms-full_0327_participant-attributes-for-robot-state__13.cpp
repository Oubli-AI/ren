class MyRoomDelegate : public livekit::RoomDelegate {
  void onParticipantAttributesChanged(
      livekit::Room&,
      const livekit::ParticipantAttributesChangedEvent& event) override {
    if (!event.participant || event.participant->identity() != "robot-1") {
      return;
    }
    for (const auto& entry : event.changed_attributes) {
      if (entry.key == "operation_state") {
        std::cout << "Robot state changed to " << entry.value << "\n";
      }
    }
  }
};

// The delegate must remain valid for the lifetime of the room.
MyRoomDelegate delegate;
room->setDelegate(&delegate);

