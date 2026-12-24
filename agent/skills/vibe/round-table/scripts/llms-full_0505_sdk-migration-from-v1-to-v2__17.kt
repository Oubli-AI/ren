// v1
val roomSid = room.sid

// v2
coroutineScope {
  // room.getSid() is a suspend function
  val roomSid = room.getSid()
}

