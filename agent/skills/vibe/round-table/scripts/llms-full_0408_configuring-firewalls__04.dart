final room = Room();
await room.connect(
  url,
  token,
  connectOptions: const ConnectOptions(
    // Don't set iceServers, as this replaces LiveKit Cloud's TURN servers.
    rtcConfiguration: RTCConfiguration(
      iceTransportPolicy: RTCIceTransportPolicy.relay,
    ),
  ),
);

