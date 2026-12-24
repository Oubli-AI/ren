room.on(
  RoomEvent.ParticipantAttributesChanged,
  (changed: Record<string, string>, participant: Participant) => {
    if (participant.identity !== 'robot-1') {
      return;
    }
    const state = changed['operation_state'];
    if (state) {
      console.log(`Robot state changed to ${state}`);
    }
  }
);

