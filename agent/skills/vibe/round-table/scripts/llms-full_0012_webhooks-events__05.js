import { RoomEvent, ConnectionQuality } from 'livekit-client';

// Fires on the Room for any participant
room.on(RoomEvent.ConnectionQualityChanged, (quality, participant) => {
  if (quality === ConnectionQuality.Lost) {
    console.log(`${participant.identity} lost connection`);
  }
});

// Read the current value at any time
const quality = room.localParticipant.connectionQuality;

