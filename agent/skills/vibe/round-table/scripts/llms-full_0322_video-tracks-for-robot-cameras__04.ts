import {
  LocalVideoTrack,
  TrackPublishOptions,
  TrackSource,
  VideoBufferType,
  VideoFrame,
  VideoSource,
} from '@livekit/rtc-node';

const WIDTH = 1280;
const HEIGHT = 720;

const source = new VideoSource(WIDTH, HEIGHT);
const track = LocalVideoTrack.createVideoTrack(
  'front_camera',
  source,
);

const options = new TrackPublishOptions();
options.source = TrackSource.SOURCE_CAMERA;

await room.localParticipant.publishTrack(track, options);

// Push one frame for every frame your camera produces.
while (true) {
  // Fill data with WIDTH * HEIGHT * 4 bytes of RGBA pixels.
  const data = new Uint8Array(WIDTH * HEIGHT * 4);

  const frame = new VideoFrame(
    data,
    WIDTH,
    HEIGHT,
    VideoBufferType.RGBA,
  );
  source.captureFrame(frame);
}

