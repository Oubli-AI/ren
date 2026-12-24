import LiveKitComponents

let tokenSource = SandboxTokenSource(id: "<your development token server id>")
let session = Session.withAgent(
    "my-agent",
    tokenSource: tokenSource,
    options: SessionOptions(encryption: .sharedKey("your-shared-key"))
)

await session.start()

