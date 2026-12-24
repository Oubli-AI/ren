require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

update = LiveKit::Proto::SIPOutboundTrunkUpdate.new(
  name: "My updated outbound trunk",
  numbers: LiveKit::Proto::ListUpdate.new(
    add: ["+15220501011"],    # Add specific numbers to the trunk
    remove: ["+15105550100"], # Remove specific numbers from the trunk
  )
)

trunk = lkapi.sip.update_sip_outbound_trunk_fields("<sip-trunk-id>", update)

puts trunk

