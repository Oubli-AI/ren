require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

rule_id = "<dispatch-rule-id>"

rule = LiveKit::Proto::SIPDispatchRuleInfo.new(
  name: "My replaced dispatch rule",
  trunk_ids: ["<trunk-id1>", "<trunk-id2>"],
  hide_phone_number: false,
  metadata: "{\"is_internal\": true}",
  rule: LiveKit::Proto::SIPDispatchRule.new(
    dispatch_rule_direct: LiveKit::Proto::SIPDispatchRuleDirect.new(
      room_name: "caller-room",
      pin: "1212"
    )
  )
)

resp = lkapi.sip.update_sip_dispatch_rule(rule_id, rule)

puts resp

