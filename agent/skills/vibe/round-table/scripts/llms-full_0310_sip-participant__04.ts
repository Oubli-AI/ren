import { RoomEvent } from '@livekit/rtc-node';

ctx.room.on(RoomEvent.ParticipantAttributesChanged, (changedAttributes, participant) => {
  console.log('Participant attributes changed:', changedAttributes);
});

