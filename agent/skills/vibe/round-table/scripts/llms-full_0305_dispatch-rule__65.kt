import io.livekit.server.LiveKitAPI
import io.livekit.server.SipDispatchRuleDirect
import io.livekit.server.UpdateSipDispatchRuleOptions

val api = LiveKitAPI.createClient(
  host = System.getenv("LIVEKIT_URL"),
  apiKey = System.getenv("LIVEKIT_API_KEY"),
  secret = System.getenv("LIVEKIT_API_SECRET")
)

val response = api.sip.updateSipDispatchRule(
    sipDispatchRuleId = "<dispatch-rule-id>",
    options = UpdateSipDispatchRuleOptions(
        name = "My replaced dispatch rule",
        trunkIds = listOf("<trunk-id1>", "<trunk-id2>"),
        metadata = "{\"is_internal\": true}",
        rule = SipDispatchRuleDirect(
            roomName = "caller-room"
        )
    )).execute()

if (response.isSuccessful) {
    val dispatchRule = response.body()
    println("Dispatch rule replaced: ${dispatchRule}")
}

