from livekit import rtc

source = rtc.VideoSource(width, height)
track = rtc.LocalVideoTrack.create_video_track("camera", source)

options = rtc.TrackPublishOptions(
    source=rtc.TrackSource.SOURCE_CAMERA,
    frame_metadata_features=[
        rtc.FrameMetadataFeature.FMF_USER_TIMESTAMP,
        rtc.FrameMetadataFeature.FMF_FRAME_ID,
    ],
)

publication = await room.local_participant.publish_track(track, options)

