require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
lkapi.egress.stop_egress('egress-id')

