require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
info = lkapi.egress.start_track_egress(
  'my-room',
  'wss://my-websocket-server.com',
  'TR_XXXXXXXXXXXX',
)
puts info

