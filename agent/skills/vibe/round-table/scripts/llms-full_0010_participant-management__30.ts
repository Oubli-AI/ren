await api.room.updateParticipant(roomName, identity, {
  metadata: JSON.stringify({ some: 'values' }),
});

