use livekit_api::services::{egress::EgressListOptions, LiveKitApi};

let api = LiveKitApi::with_api_key(host, api_key, api_secret);
let res = api.egress().list_egress(EgressListOptions::default()).await?;

