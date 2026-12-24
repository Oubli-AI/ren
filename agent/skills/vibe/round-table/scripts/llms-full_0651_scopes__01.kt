// ✅ This works!
// rememberRoomInfo depends on the RoomLocal which is provided by RoomScope.
@Composable
fun MyPage() {
  RoomScope {
    val roomInfo = rememberRoomInfo()
  }
}

// ✅ This works!
// The RoomScope does not have to be an immediate parent of the composable needing RoomLocal.
@Composable
fun MyPage() {
    RoomScope {
        MyCustomComposable()
    }
}

@Composable
fun MyCustomComposable() {
    val roomInfo = rememberRoomInfo()
}

// ❌ This will cause an error!
// rememberRoomInfo depends on a parent scope to provide the RoomLocal.
@Composable
fun MyPage() {
  RoomScope {}
  val roomInfo = rememberRoomInfo()
}


