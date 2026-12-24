use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let info = api
    .egress()
    .start_egress(proto::StartEgressRequest {
        source: Some(proto::start_egress_request::Source::Web(proto::WebSource {
            url: "https://my-page.com/scene".to_string(),
            await_start_signal: true,
            ..Default::default()
        })),
        outputs: vec![proto::Output {
            config: Some(proto::output::Config::Stream(proto::StreamOutput {
                protocol: proto::StreamProtocol::Rtmp as i32,
                urls: vec!["rtmps://live.example.com/live/stream-key".to_string()],
            })),
            ..Default::default()
        }],
        ..Default::default()
    })
    .await?;

