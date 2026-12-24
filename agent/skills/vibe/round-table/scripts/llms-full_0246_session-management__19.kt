val tokenSource = remember {
    TokenSource.fromSandboxTokenServer("<your development token server id>")
}
val session = rememberSession(
    tokenSource = tokenSource,
    options = SessionOptions(encryption = E2EEOptions(sharedKey = "your-shared-key")),
)

LaunchedEffect(Unit) {
    session.start()
}

