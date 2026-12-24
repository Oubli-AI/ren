let room = Room()
try await room.connect(
    url: url,
    token: token,
    // Don't set iceServers, as this replaces LiveKit Cloud's TURN servers.
    connectOptions: ConnectOptions(iceTransportPolicy: .relay)
)

