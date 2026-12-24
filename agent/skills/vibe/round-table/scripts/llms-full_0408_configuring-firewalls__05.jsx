<LiveKitRoom
  serverUrl={url}
  token={token}
  connect={true}
  connectOptions={{
    rtcConfig: { iceTransportPolicy: 'relay' },
    // Don't set iceServers, as this replaces LiveKit Cloud's TURN servers.
  }}
>
</LiveKitRoom>

