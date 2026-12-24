let rule = proto::sip_dispatch_rule::Rule::DispatchRuleCallee(proto::SipDispatchRuleCallee {
    room_prefix: "number-".to_owned(),
    randomize: false,
    ..Default::default()
});

