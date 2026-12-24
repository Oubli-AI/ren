val session = rememberSession(
    tokenSource = tokenSource,
    options = SessionOptions(
        tokenRequestOptions = TokenRequestOptions(
            agentName = "my-agent",
            agentDeployment = "staging",
        ),
    ),
)

