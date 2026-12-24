use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let info = api
    .egress()
    .start_egress(proto::StartEgressRequest {
        room_name: "my-room".to_string(),
        source: Some(proto::start_egress_request::Source::Template(proto::TemplateSource {
            layout: "grid".to_string(),
            ..Default::default()
        })),
        outputs: vec![proto::Output {
            config: Some(proto::output::Config::File(proto::FileOutput {
                file_type: proto::EncodedFileType::Mp4 as i32,
                filepath: "my-room.mp4".to_string(),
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

