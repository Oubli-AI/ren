require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
# only specified fields are updated, all fields are optional
puts lkapi.ingress.update_ingress(
  "ingress-id",
  name: "ingress-name",
  room_name: "my-room",
  participant_identity: "my-participant",
  participant_name: "My Participant"
)

