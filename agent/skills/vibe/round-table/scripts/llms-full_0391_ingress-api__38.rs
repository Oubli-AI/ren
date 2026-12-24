use livekit_api::services::LiveKitApi;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);
let info = api.ingress().delete_ingress("ingress-id").await?;

