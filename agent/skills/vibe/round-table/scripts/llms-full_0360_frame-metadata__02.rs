use livekit::webrtc::video_frame::{FrameMetadata, VideoFrame, VideoRotation};

let mut frame = VideoFrame {
    rotation: VideoRotation::VideoRotation0,
    timestamp_us: 0,
    frame_metadata: None,
    buffer, // your filled I420 (or other) buffer
};

// Every field is optional; set `None` to omit it for this frame.
frame.frame_metadata = Some(FrameMetadata {
    user_timestamp: Some(capture_time_us),
    frame_id: Some(frame_id),
    user_data: Some(payload_bytes),
});

source.capture_frame(&frame);

