import io.livekit.server.ServerError

val response = api.room.createRoom(name = "myroom").execute()
if (!response.isSuccessful) {
    val error = ServerError.from(response)
    println("${error?.code}: ${error?.message}")
}

