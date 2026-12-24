require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

resp = lkapi.sip.list_sip_dispatch_rule()

puts resp.items

