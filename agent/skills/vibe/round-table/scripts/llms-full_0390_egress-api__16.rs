use livekit_api::services::LiveKitApi;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);
let info = api
    .egress()
    .update_stream(
        "egress-id",
        vec!["rtmp://new-url".to_string()],
        vec!["rtmp://old-url".to_string()],
    )
    .await?;

