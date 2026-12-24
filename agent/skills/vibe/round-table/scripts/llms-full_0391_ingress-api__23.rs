use livekit_api::services::ingress::IngressListFilter;
use livekit_api::services::LiveKitApi;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);
// Use IngressListFilter::All to list every ingress.
let infos = api.ingress().list_ingress(IngressListFilter::Room("my-room".to_string())).await?;

