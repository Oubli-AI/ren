// Using Session API (recommended)
val tokenSource = remember {
    TokenSource.fromLiteral(serverUrl = wsURL, participantToken = token).cached()
}
val session = rememberSession(tokenSource = tokenSource)

// Or using Room.connect directly (lower-level)
val room = LiveKit.create(applicationContext)
room.connect(wsURL, token)

