let options = CreateSIPDispatchRuleOptions {
    name: "My dispatch rule".to_owned(),
    metadata: "{\"is_internal\": true}".to_owned(),
    ..Default::default()
};

