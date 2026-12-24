val tokenSource = remember {
    TokenSource.fromSandboxTokenServer("<your development token server id>")
}
val session = rememberSession(tokenSource = tokenSource)

LaunchedEffect(Unit) {
    session.start()
}

// End the session when done
session.end()

