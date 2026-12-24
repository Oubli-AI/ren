await api.room.updateParticipant('roomName', 'participantIdentity', {
  metadata: 'new metadata',
  attributes: {
    myKey: 'myValue',
  },
});

