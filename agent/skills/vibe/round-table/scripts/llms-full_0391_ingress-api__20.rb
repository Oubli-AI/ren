require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
puts lkapi.ingress.list_ingress(
  # optional
  room_name: "my-room"
)

