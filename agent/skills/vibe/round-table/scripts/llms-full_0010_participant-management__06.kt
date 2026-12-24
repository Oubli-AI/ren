import io.livekit.server.LiveKitAPI

// createClient reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from
// the environment when omitted. For a pre-signed token (LIVEKIT_TOKEN), use
// LiveKitAPI.createClientWithToken instead.
val api = LiveKitAPI.createClient("https://my.livekit.host", "api-key", "secret")

