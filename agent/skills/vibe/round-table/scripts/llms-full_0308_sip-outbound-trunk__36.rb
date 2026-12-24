require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

# Replace an outbound trunk entirely.
trunk = LiveKit::Proto::SIPOutboundTrunkInfo.new(
  name: "My replaced outbound trunk",
  address: "sip.telnyx.com",
  numbers: ["+15105550100"],
  transport: LiveKit::Proto::SIPTransport::SIP_TRANSPORT_AUTO,
  auth_username: ENV['SIP_AUTH_USERNAME'],
  auth_password: ENV['SIP_AUTH_PASSWORD'],
)

updated_trunk = lkapi.sip.update_sip_outbound_trunk("<sip-trunk-id>", trunk)

puts updated_trunk

