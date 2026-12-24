/* 1️⃣ RoomScope provides the RoomLocal. */
RoomScope(
  url = "server-url",
  token = "user-access-token",
  connect = true,
) {
  /* 2️⃣ rememberRoomInfo uses the RoomLocal to retrieve information about the room. */
  val roomInfo = rememberRoomInfo()
}

