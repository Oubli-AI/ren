use livekit_api::services::egress::{EgressOutput, TrackCompositeOptions};
use livekit_api::services::egress::encoding::H264_720P_30;
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;
use livekit_protocol::segmented_file_output::Output;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

// a placeholder RTMP output is needed to ensure stream urls can be added to it later
let stream = proto::StreamOutput {
    protocol: proto::StreamProtocol::Rtmp as i32,
    urls: vec![],
};
let segments = proto::SegmentedFileOutput {
    filename_prefix: "my-output".to_string(),
    playlist_name: "my-output.m3u8".to_string(),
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

let info = api
    .egress()
    .start_track_composite_egress(
        "my-room",
        vec![EgressOutput::Stream(stream), EgressOutput::Segments(segments)],
        TrackCompositeOptions {
            audio_track_id: "TR_AUDIO_TRACK_ID".to_string(),
            video_track_id: "TR_VIDEO_TRACK_ID".to_string(),
            encoding: H264_720P_30,
        },
    )
    .await?;

// add new output URL to the stream
api.egress()
    .update_stream(&info.egress_id, vec!["rtmp://new-server.com/live/stream-key".to_string()], vec![])
    .await?;

// remove an output URL from the stream
api.egress()
    .update_stream(&info.egress_id, vec![], vec!["rtmp://new-server.com/live/stream-key".to_string()])
    .await?;

