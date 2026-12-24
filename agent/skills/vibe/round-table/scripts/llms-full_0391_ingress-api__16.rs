use livekit_api::services::ingress::CreateIngressOptions;
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);
let info = api
    .ingress()
    .create_ingress(
        proto::IngressInput::UrlInput,
        CreateIngressOptions {
            name: "my-ingress".to_string(),
            room_name: "my-room".to_string(),
            participant_identity: "my-participant".to_string(),
            participant_name: "My Participant".to_string(),
            url: "https://domain.com/video.m3u8".to_string(), // or "srt://domain.com:7001"
            ..Default::default()
        },
    )
    .await?;

