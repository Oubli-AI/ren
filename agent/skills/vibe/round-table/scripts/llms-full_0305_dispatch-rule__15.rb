require 'livekit'

name = "My dispatch rule"
room_name = "open-room"

lkapi = LiveKit::LiveKitAPI.new

rule = LiveKit::Proto::SIPDispatchRule.new(
  dispatch_rule_direct: LiveKit::Proto::SIPDispatchRuleDirect.new(
    room_name: room_name,
  )
)

begin
  resp = lkapi.sip.create_sip_dispatch_rule(
    rule,
    name: name,
  )
  puts resp
rescue LiveKit::ServerError => e
  puts "#{e.code} error: #{e.message}"
end

