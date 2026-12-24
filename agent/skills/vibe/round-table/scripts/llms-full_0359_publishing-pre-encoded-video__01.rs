use livekit::options::{TrackPublishOptions, VideoCodec, VideoEncoderBackend};
use livekit::prelude::*;
use livekit::webrtc::{
  video_frame::{EncodedFrameType, EncodedVideoCodec, EncodedVideoFrame},
  video_source::{native::NativeVideoSource, RtcVideoSource, VideoResolution}
};

const WIDTH: u32 = 1920;
const HEIGHT: u32 = 1080;

let resolution = VideoResolution { width: WIDTH, height: HEIGHT };
let source = NativeVideoSource::new_encoded(resolution.clone());
let track = LocalVideoTrack::create_video_track(
    "camera",
    RtcVideoSource::Native(source.clone()),
);

let options = TrackPublishOptions {
    video_codec: VideoCodec::H264,
    video_encoder: VideoEncoderBackend::PreEncoded,
    simulcast: false,
    source: TrackSource::Camera,
    ..Default::default()
};

room.local_participant()
    .publish_track(LocalTrack::Video(track), options)
    .await?;

loop {
    // Read one complete access unit from your encoder.
    let (payload, timestamp_us, is_keyframe) = next_access_unit()?;
    let frame = EncodedVideoFrame {
        codec: EncodedVideoCodec::H264,
        payload: &payload,
        timestamp_us,
        frame_type: if is_keyframe {
            EncodedFrameType::Key
        } else {
            EncodedFrameType::Delta
        },
        resolution: resolution.clone(),
        frame_metadata: None,
    };

    if !source.capture_encoded_frame(&frame) {
        // The source did not accept this frame.
        continue;
    }

    if source.take_keyframe_request() {
        // Ask your encoder to produce a key frame.
    }
    if let Some(target) = source.take_rate_control_request() {
        // Update your encoder with target.target_bitrate_bps
        // and target.framerate_fps.
    }
}

