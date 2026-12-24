const room = new Room();
await room.connect(url, token, {
  rtcConfig: { iceTransportPolicy: 'relay' },
  // Don't set iceServers, as this replaces LiveKit Cloud's TURN servers.
});

