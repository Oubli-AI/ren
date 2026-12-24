import io.livekit.android.ConnectOptions
import io.livekit.android.LiveKit
import livekit.org.webrtc.PeerConnection

val room = LiveKit.create(context)
room.connect(
    url,
    token,
    ConnectOptions(
        // Pass an empty list. Any ICE servers you set here or in ConnectOptions.iceServers
        // replace LiveKit Cloud's TURN servers.
        rtcConfig = PeerConnection.RTCConfiguration(emptyList()).apply {
            iceTransportsType = PeerConnection.IceTransportsType.RELAY
        },
    ),
)

