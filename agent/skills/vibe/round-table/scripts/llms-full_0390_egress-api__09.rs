use livekit_api::services::LiveKitApi;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);
let info = api.egress().update_layout(egress_id, "grid-light").await?;

