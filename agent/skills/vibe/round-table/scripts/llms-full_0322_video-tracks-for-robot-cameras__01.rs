use livekit::options::TrackPublishOptions;
use livekit::prelude::*;
use livekit::webrtc::video_frame::{
    I420Buffer, VideoFrame, VideoRotation,
};
use livekit::webrtc::video_source::native::NativeVideoSource;
use livekit::webrtc::video_source::{RtcVideoSource, VideoResolution};

const WIDTH: u32 = 1280;
const HEIGHT: u32 = 720;

let source = NativeVideoSource::new(
    VideoResolution { width: WIDTH, height: HEIGHT },
    false, // Camera content, not a screen share
);
let track = LocalVideoTrack::create_video_track(
    "front_camera",
    RtcVideoSource::Native(source.clone()),
);

let options = TrackPublishOptions {
    source: TrackSource::Camera,
    ..Default::default()
};

room.local_participant()
    .publish_track(LocalTrack::Video(track), options)
    .await?;

// Push one frame for every frame your camera produces.
loop {
    let mut frame = VideoFrame {
        rotation: VideoRotation::VideoRotation0,
        timestamp_us: 0, // Zero lets LiveKit set the timestamp
        frame_metadata: None,
        buffer: I420Buffer::new(WIDTH, HEIGHT),
    };

    let (stride_y, stride_u, stride_v) = frame.buffer.strides();
    let (data_y, data_u, data_v) = frame.buffer.data_mut();

    // Copy the Y, U, and V planes of the current camera frame
    // into data_y, data_u, and data_v. Each row is stride_y,
    // stride_u, or stride_v bytes.

    source.capture_frame(&frame);
}

