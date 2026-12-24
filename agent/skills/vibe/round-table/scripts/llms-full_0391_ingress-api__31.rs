use livekit_api::services::ingress::UpdateIngressOptions;
use livekit_api::services::LiveKitApi;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);
let info = api
    .ingress()
    .update_ingress(
        "ingress-id",
        UpdateIngressOptions {
            name: "my-other-ingress".to_string(),
            room_name: "my-other-room".to_string(),
            participant_identity: "my-other-participant".to_string(),
            participant_name: "My Other Participant".to_string(),
            ..Default::default()
        },
    )
    .await?;

