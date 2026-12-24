from livekit.api import ListParticipantsRequest

res = await lkapi.room.list_participants(ListParticipantsRequest(room=room_name))

