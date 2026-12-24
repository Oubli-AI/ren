require 'json'

lkapi.room.update_participant(
  room: room_name,
  identity: identity,
  metadata: { some: 'values' }.to_json,
)

