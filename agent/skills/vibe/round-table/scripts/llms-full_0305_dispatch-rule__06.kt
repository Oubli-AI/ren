import io.livekit.server.LiveKitAPI
import io.livekit.server.SipDispatchRuleIndividual
import io.livekit.server.CreateSipDispatchRuleOptions
import livekit.LivekitRoom.RoomConfiguration
import livekit.LivekitAgentDispatch

val api = LiveKitAPI.createClient(
  host = System.getenv("LIVEKIT_URL"),
  apiKey = System.getenv("LIVEKIT_API_KEY"),
  secret = System.getenv("LIVEKIT_API_SECRET")
)

val rule = SipDispatchRuleIndividual(
    roomPrefix = "call-"
)

val roomConfig = RoomConfiguration.newBuilder()
    .addAgents(
        LivekitAgentDispatch.RoomAgentDispatch.newBuilder()
            .setAgentName("inbound-agent")
            .setMetadata("job dispatch metadata")
            .build()
    )
    .build()

val response = api.sip.createSipDispatchRule(
    rule = rule,
    options = CreateSipDispatchRuleOptions(
      name = "My dispatch rule",
      roomConfig = roomConfig
    )
).execute()

if (response.isSuccessful) {
    val dispatchRule = response.body()
    println("Dispatch rule created: ${dispatchRule}")
}

