from livekit.api import CreateRoomRequest

room = await lkapi.room.create_room(CreateRoomRequest(
  name="my-robot",
  min_playout_delay=0,
  max_playout_delay=10,
))

