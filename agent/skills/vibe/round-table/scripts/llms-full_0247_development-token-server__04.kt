val tokenSource = remember {
    TokenSource.fromDevelopmentTokenServer("<your development token server id>").cached()
}
val session = rememberSession(
    tokenSource = tokenSource,
    options = SessionOptions(
        // Optional: for agent dispatch
        tokenRequestOptions = TokenRequestOptions(agentName = "my-agent")
    )
)

Column {
    SessionScope(session = session) { session ->
        val coroutineScope = rememberCoroutineScope()
        var shouldConnect by remember { mutableStateOf(false) }

        LaunchedEffect(shouldConnect) {
            if (shouldConnect) {

                val result = session.start()

                // Handle if the session fails to connect.
                if (result.isFailure) {
                    Toast.makeText(context, "Error connecting to the session.", Toast.LENGTH_SHORT).show()
                    shouldConnect = false
                }
            } else {
                session.end()
            }
        }
        Button(onClick = { shouldConnect = !shouldConnect }) {
            Text(
                if (shouldConnect) {
                    "Disconnect"
                } else {
                    "Connect"
                }
            )
        }
    }
}

