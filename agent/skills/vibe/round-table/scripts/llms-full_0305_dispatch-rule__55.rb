require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

rule_id = "<dispatch-rule-id>"

update = LiveKit::Proto::SIPDispatchRuleUpdate.new(
  name: "My updated dispatch rule",
  trunk_ids: LiveKit::Proto::ListUpdate.new(
    set: ["<trunk-id1>", "<trunk-id2>"]
  ),
  metadata: "{\"is_internal\": false}"
)

resp = lkapi.sip.update_sip_dispatch_rule_fields(rule_id, update)

puts resp

