import io.livekit.server.LiveKitAPI
import io.livekit.server.SipDispatchRuleDirect
import io.livekit.server.CreateSipDispatchRuleOptions
import io.livekit.server.ServerError

val api = LiveKitAPI.createClient(
  host = System.getenv("LIVEKIT_URL"),
  apiKey = System.getenv("LIVEKIT_API_KEY"),
  secret = System.getenv("LIVEKIT_API_SECRET")
)

val rule = SipDispatchRuleDirect(
    roomName = "open-room"
)

val response = api.sip.createSipDispatchRule(
    rule = rule,
    options = CreateSipDispatchRuleOptions(
      name = "My dispatch rule"
    )
).execute()

if (response.isSuccessful) {
    val dispatchRule = response.body()
    println("Dispatch rule created: ${dispatchRule}")
} else {
    val error = ServerError.from(response)
    println("${error?.code} error: ${error?.message}")
}

