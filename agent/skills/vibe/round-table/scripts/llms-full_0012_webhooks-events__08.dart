final listener = room.createListener();

listener.on<ParticipantConnectionQualityUpdatedEvent>((event) {
  if (event.connectionQuality == ConnectionQuality.lost) {
    print('${event.participant.identity} lost connection');
  }
});

// Read the current value at any time
final quality = room.localParticipant?.connectionQuality;

