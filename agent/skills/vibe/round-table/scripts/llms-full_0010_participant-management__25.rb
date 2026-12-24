# Promotes an audience member to a speaker
lkapi.room.update_participant(
  room: room_name,
  identity: identity,
  permission: LiveKit::Proto::ParticipantPermission.new(
    can_subscribe: true,
    can_publish: true,
    can_publish_data: true,
  ),
)

# ...and later move them back to audience
lkapi.room.update_participant(
  room: room_name,
  identity: identity,
  permission: LiveKit::Proto::ParticipantPermission.new(
    can_subscribe: true,
    can_publish: false,
    can_publish_data: true,
  ),
)

