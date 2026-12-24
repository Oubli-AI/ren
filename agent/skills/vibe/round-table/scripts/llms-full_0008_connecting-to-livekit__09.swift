// Using Session API (recommended)
import LiveKitComponents

let tokenSource = LiteralTokenSource(serverUrl: wsURL, participantToken: token)
let session = Session(tokenSource: tokenSource)

// Or using Room.connect directly (lower-level)
let room = Room()
try await room.connect(url: wsURL, token: token)

