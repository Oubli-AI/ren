val room = api.room.createRoom(
    name = "myroom",
    emptyTimeout = 10 * 60, // 10 minutes
    maxParticipants = 20,
).execute().body()

