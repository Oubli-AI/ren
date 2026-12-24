// Avoid!
// val roomName = room.name

// Instead, use its flow and collect as state.
val roomName by room::name.flow.collectAsState()

