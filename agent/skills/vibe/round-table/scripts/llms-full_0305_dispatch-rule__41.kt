val response = api.sip.createSipDispatchRule(
    rule = rule,
    options = CreateSipDispatchRuleOptions(
      name = "My dispatch rule",
      attributes = mapOf(
        "<key_name1>" to "<value1>",
        "<key_name2>" to "<value2>"
      )
    )
).execute()

