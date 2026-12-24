use livekit_api::services::egress::encoding::EncodingOptions;
use livekit_api::services::egress::{EgressOutput, ParticipantEgressOptions};
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;
use livekit_protocol::image_output;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let stream = proto::StreamOutput {
    protocol: proto::StreamProtocol::Srt as i32,
    urls: vec!["srt://my-srt-server:9999".to_string()],
};
let images = proto::ImageOutput {
    capture_interval: 5,
    width: 1280,
    height: 720,
    filename_prefix: "{room_name}/{publisher_identity}".to_string(),
    filename_suffix: proto::ImageFileSuffix::ImageSuffixTimestamp as i32,
    disable_manifest: true,
    output: Some(image_output::Output::Azure(proto::AzureBlobUpload {
        account_name: "my-account-name".to_string(),
        account_key: "my-account-key".to_string(),
        container_name: "my-container".to_string(),
    })),
    ..Default::default()
};

let info = api
    .egress()
    .start_participant_egress(
        "my-room",
        "participant-to-record",
        vec![EgressOutput::Stream(stream), EgressOutput::Image(images)],
        ParticipantEgressOptions {
            screenshare: false,
            encoding: EncodingOptions {
                width: 1280,
                height: 720,
                framerate: 30,
                audio_codec: proto::AudioCodec::Aac,
                audio_bitrate: 128,
                video_codec: proto::VideoCodec::H264High,
                video_bitrate: 5000,
                keyframe_interval: 2.0,
                ..EncodingOptions::default()
            },
        },
    )
    .await?;

