use livekit::options::{FrameMetadataFeatures, TrackPublishOptions};
use livekit::prelude::*;

let mut features = FrameMetadataFeatures::default();
features.user_timestamp = true;
features.frame_id = true;
features.user_data = true;

let options = TrackPublishOptions {
    source: TrackSource::Camera,
    frame_metadata_features: features,
    ..Default::default()
};

room.local_participant()
    .publish_track(LocalTrack::Video(track), options)
    .await?;

