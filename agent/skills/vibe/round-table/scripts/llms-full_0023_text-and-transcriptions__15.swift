let text = "Hello how are you today?"
let info = try await room.localParticipant.sendText(text, for: "lk.chat")

