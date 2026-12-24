// `withAgent` doesn't take a deployment, so build the session with `tokenOptions`:
let session = Session(
    tokenSource: tokenSource,
    tokenOptions: TokenRequestOptions(agentName: "my-agent", agentDeployment: "staging")
)

