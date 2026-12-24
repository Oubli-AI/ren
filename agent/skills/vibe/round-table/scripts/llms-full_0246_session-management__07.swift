import LiveKitComponents

let tokenSource = SandboxTokenSource(id: "<your development token server id>")
let session = Session.withAgent("my-agent", tokenSource: tokenSource)

// Start the session
await session.start()

// End the session
await session.end()

