// Subscribe to new track
await api.room.updateSubscriptions('myroom', 'receiving-participant-identity', ['TR_TRACKID'], true);

// Unsubscribe from existing track
await api.room.updateSubscriptions('myroom', 'receiving-participant-identity', ['TR_TRACKID'], false);

