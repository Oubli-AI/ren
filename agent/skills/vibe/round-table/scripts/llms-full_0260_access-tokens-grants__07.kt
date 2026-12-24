import io.livekit.server.AccessToken
import io.livekit.server.CanPublish
import io.livekit.server.CanPublishData
import io.livekit.server.CanSubscribe
import io.livekit.server.RoomJoin
import io.livekit.server.RoomName

val token = AccessToken(System.getenv("LIVEKIT_API_KEY"), System.getenv("LIVEKIT_API_SECRET"))
token.identity = "participant-identity"

token.addGrants(
    RoomJoin(true),
    RoomName("my-room"),
    CanSubscribe(true),
    CanPublish(false),
    CanPublishData(false),
)

println(token.toJwt())

