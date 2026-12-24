require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
lkapi.egress.update_layout(egress_id, 'grid-light')

