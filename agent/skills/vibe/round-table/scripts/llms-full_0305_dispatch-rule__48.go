  // Create a request
  request := &livekit.CreateSIPDispatchRuleRequest{
    DispatchRule: &livekit.SIPDispatchRuleInfo{
      Rule: rule,
      Name: "My dispatch rule",
      Metadata: "{\"is_internal\": true}",
    },
  }

