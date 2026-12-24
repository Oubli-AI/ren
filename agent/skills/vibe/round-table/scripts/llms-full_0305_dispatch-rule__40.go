  // Create a request
  request := &livekit.CreateSIPDispatchRuleRequest{
    DispatchRule: &livekit.SIPDispatchRuleInfo{
      Rule: rule,
      Name: "My dispatch rule",
      Attributes: map[string]string{
        "<key_name1>": "<value1>",
        "<key_name2>": "<value2>",
      },
    },
  }

