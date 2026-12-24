use livekit_api::services::LiveKitApi;

// The Rust SDK reads only LIVEKIT_API_KEY and LIVEKIT_API_SECRET from the
// environment (via LiveKitApi::new). The host is always explicit, and there's
// no LIVEKIT_TOKEN fallback.
let api = LiveKitApi::with_api_key("https://my.livekit.host", "api-key", "secret");

