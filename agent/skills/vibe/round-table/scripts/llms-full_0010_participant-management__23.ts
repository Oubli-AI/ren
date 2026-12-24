// Promotes an audience member to a speaker
await api.room.updateParticipant(roomName, identity, {
  permission: {
    canSubscribe: true,
    canPublish: true,
    canPublishData: true,
  },
});

// ...and later move them back to audience
await api.room.updateParticipant(roomName, identity, {
  permission: {
    canSubscribe: true,
    canPublish: false,
    canPublishData: true,
  },
});

