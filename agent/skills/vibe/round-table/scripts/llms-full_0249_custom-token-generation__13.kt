import io.livekit.server.AccessToken
import io.livekit.server.RoomJoin
import io.livekit.server.RoomName
import livekit.LivekitAgentDispatch
import livekit.LivekitRoom.RoomConfiguration

val agentName = "my-agent" // Optional: for agent dispatch

val token = AccessToken(System.getenv("LIVEKIT_API_KEY"), System.getenv("LIVEKIT_API_SECRET"))
token.identity = "identity"
token.name = "name"
token.addGrants(RoomJoin(true), RoomName("my-room"))

// Optional: Add agent dispatch for 1:1 agent applications
if (agentName.isNotEmpty()) {
    token.roomConfiguration = with(RoomConfiguration.newBuilder()) {
        addAgents(
            LivekitAgentDispatch.RoomAgentDispatch.newBuilder()
                .setAgentName(agentName)
                .build()
        )
        build()
    }
}

println(token.toJwt())

