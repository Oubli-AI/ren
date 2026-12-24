import io.livekit.server.LiveKitAPI

val roomName = "my-room"
val agentName = "test-agent"

fun createExplicitDispatch() {
    val api = LiveKitAPI.createClient()
    val response = api.agentDispatch.createDispatch(
        room = roomName,
        agentName = agentName,
        metadata = """{"user_id": "12345"}""",
    ).execute().body()
    if (response != null) {
        println("successfully dispatched agent ${response.agentName} to ${response.room}")
    } else {
        println("failed to create dispatch")
    }
}

