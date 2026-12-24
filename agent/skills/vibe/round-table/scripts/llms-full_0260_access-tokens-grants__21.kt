import io.livekit.server.AccessToken
import io.livekit.server.RoomJoin
import io.livekit.server.RoomName
import livekit.LivekitAgentDispatch
import livekit.LivekitRoom.RoomConfiguration

val token = AccessToken(System.getenv("LIVEKIT_API_KEY"), System.getenv("LIVEKIT_API_SECRET"))
token.identity = "participant-identity"
token.name = "participant-name"

token.addGrants(RoomJoin(true), RoomName("room-name"))

token.roomConfiguration = with(RoomConfiguration.newBuilder()) {
    maxParticipants = 10
    addAgents(
        LivekitAgentDispatch.RoomAgentDispatch.newBuilder()
            .setAgentName("my-agent")
            .setMetadata("test-metadata")
            .build()
    )
    build()
}

println(token.toJwt())

