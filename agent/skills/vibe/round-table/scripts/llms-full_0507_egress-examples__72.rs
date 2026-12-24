use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let info = api
    .egress()
    .start_egress(proto::StartEgressRequest {
        room_name: "my-room".to_string(),
        source: Some(proto::start_egress_request::Source::Media(proto::MediaSource {
            video: Some(proto::media_source::Video::VideoTrackId("TR_VIDEO_TRACK_ID".to_string())),
            ..Default::default()
        })),
        encoding: Some(proto::start_egress_request::Encoding::Preset(
            proto::EncodingOptionsPreset::Passthrough as i32,
        )),
        outputs: vec![proto::Output {
            config: Some(proto::output::Config::File(proto::FileOutput {
                filepath: "my-track".to_string(),
                ..Default::default()
            })),
            ..Default::default()
        }],
        storage: Some(proto::StorageConfig {
            provider: Some(proto::storage_config::Provider::S3(proto::S3Upload {
                bucket: "my-bucket".to_string(),
                ..Default::default()
            })),
        }),
        ..Default::default()
    })
    .await?;

