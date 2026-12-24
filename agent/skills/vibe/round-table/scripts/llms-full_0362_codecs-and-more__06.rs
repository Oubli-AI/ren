let source = NativeVideoSource::new(VideoResolution { width: 1280, height: 720 }, false);
let track = LocalVideoTrack::create_video_track("camera", RtcVideoSource::Native(source));

let options = TrackPublishOptions {
    video_encoding: VideoEncoding { max_bitrate: 1_500_000, max_framerate: 30.0 }.into(),
    simulcast_layers: vec![video::H180, video::H360].into(),
    source: TrackSource::Camera,
    ..Default::default()
};
room.local_participant()
    .publish_track(LocalTrack::Video(track), options)
    .await?;

