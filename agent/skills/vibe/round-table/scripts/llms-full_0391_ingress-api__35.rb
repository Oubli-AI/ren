require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
puts lkapi.ingress.delete_ingress("ingress-id")

