import io.livekit.server.SipDispatchRuleCallee

// Create a dispatch rule to place callers to the same phone number in the same room
val rule = SipDispatchRuleCallee(
    roomPrefix = "number-",
    randomize = false,
)

