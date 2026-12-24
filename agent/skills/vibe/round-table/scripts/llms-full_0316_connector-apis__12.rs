use livekit_api::services::LiveKitApi;

// Reads LIVEKIT_API_KEY and LIVEKIT_API_SECRET from the environment.
// A wss:// URL is converted to https:// internally.
let api = LiveKitApi::new(&std::env::var("LIVEKIT_URL")?)?;
// Access the connector service via api.connector()

