use futures::StreamExt;
use livekit::webrtc::video_stream::native::NativeVideoStream;

// Inspect the features negotiated for this publication.
let features = publication.frame_metadata_features();

let mut stream = NativeVideoStream::new(video_track.rtc_track());
while let Some(frame) = stream.next().await {
    if let Some(metadata) = &frame.frame_metadata {
        if let Some(user_timestamp) = metadata.user_timestamp {
            // Compare against the local clock to measure latency.
        }
        if let Some(frame_id) = metadata.frame_id {
            // Detect gaps in the frame sequence.
        }
        if let Some(user_data) = metadata.user_data.as_deref() {
            // Decode your per-frame payload.
        }
    }
}

