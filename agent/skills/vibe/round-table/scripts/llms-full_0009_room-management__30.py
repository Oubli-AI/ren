from livekit import api

try:
    await lkapi.room.create_room(api.CreateRoomRequest(name="myroom"))
except api.ServerError as e:
    print(e.code, e.message)

