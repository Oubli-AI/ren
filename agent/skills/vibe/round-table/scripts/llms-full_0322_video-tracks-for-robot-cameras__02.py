from livekit import rtc

WIDTH = 1280
HEIGHT = 720

source = rtc.VideoSource(WIDTH, HEIGHT)
track = rtc.LocalVideoTrack.create_video_track("front_camera", source)
options = rtc.TrackPublishOptions(
    source=rtc.TrackSource.SOURCE_CAMERA,
)

publication = await room.local_participant.publish_track(
    track, options
)

# Push one frame for every frame your camera produces.
while True:
    # WIDTH * HEIGHT * 4 bytes of RGBA pixels from the camera.
    buffer = ...

    frame = rtc.VideoFrame(
        WIDTH, HEIGHT, rtc.VideoBufferType.RGBA, buffer
    )
    source.capture_frame(frame)

