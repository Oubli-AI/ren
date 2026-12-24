require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

# to list egress on myroom
lkapi.egress.list_egress(room_name: 'myroom')

# to list all egresses
lkapi.egress.list_egress

