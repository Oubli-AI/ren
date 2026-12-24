require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
info = lkapi.ingress.create_ingress(
  :RTMP_INPUT, # Or WHIP_INPUT
  name: "my-ingress",
  room_name: "my-room",
  participant_identity: "my-participant",
  participant_name: "My Participant",
  enable_transcoding: true
)
puts info.ingress_id

