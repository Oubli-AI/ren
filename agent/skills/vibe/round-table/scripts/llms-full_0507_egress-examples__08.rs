use livekit_api::services::egress::{EgressOutput, RoomCompositeOptions};
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;
use livekit_protocol::segmented_file_output::Output;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let segments = proto::SegmentedFileOutput {
    filename_prefix: "my-output".to_string(),
    playlist_name: "my-output.m3u8".to_string(),
    live_playlist_name: "my-output-live.m3u8".to_string(),
    segment_duration: 2,
    output: Some(Output::S3(proto::S3Upload {
        access_key: "".to_string(),
        secret: "".to_string(),
        bucket: "my-bucket".to_string(),
        force_path_style: true,
        ..Default::default()
    })),
    ..Default::default()
};

let res = api
    .egress()
    .start_room_composite_egress(
        "my-room",
        vec![EgressOutput::Segments(segments)],
        RoomCompositeOptions {
            layout: "speaker".to_string(),
            custom_base_url: "https://my-custom-template.com".to_string(),
            ..Default::default()
        },
    )
    .await?;

