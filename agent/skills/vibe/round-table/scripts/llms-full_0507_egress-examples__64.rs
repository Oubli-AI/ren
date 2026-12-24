use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let audio = proto::AudioConfig {
    routes: vec![
        proto::AudioRoute {
            r#match: Some(proto::audio_route::Match::ParticipantKind(
                proto::participant_info::Kind::Agent as i32,
            )),
            channel: proto::AudioChannel::Left as i32,
        },
        proto::AudioRoute {
            r#match: Some(proto::audio_route::Match::ParticipantKind(
                proto::participant_info::Kind::Standard as i32,
            )),
            channel: proto::AudioChannel::Right as i32,
        },
    ],
    ..Default::default()
};

let info = api
    .egress()
    .start_egress(proto::StartEgressRequest {
        room_name: "my-room".to_string(),
        source: Some(proto::start_egress_request::Source::Media(proto::MediaSource {
            audio: Some(audio),
            ..Default::default()
        })),
        outputs: vec![proto::Output {
            config: Some(proto::output::Config::File(proto::FileOutput {
                file_type: proto::EncodedFileType::Ogg as i32,
                filepath: "conversation.ogg".to_string(),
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

