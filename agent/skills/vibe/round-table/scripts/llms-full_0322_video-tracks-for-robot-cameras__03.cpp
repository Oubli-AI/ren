#include "livekit/local_video_track.h"
#include "livekit/video_frame.h"
#include "livekit/video_source.h"

constexpr int kWidth = 1280;
constexpr int kHeight = 720;

auto source = std::make_shared<livekit::VideoSource>(kWidth, kHeight);
auto track = livekit::LocalVideoTrack::createLocalVideoTrack(
    "front_camera", source);

livekit::TrackPublishOptions options;
options.source = livekit::TrackSource::SOURCE_CAMERA;

if (auto local_participant = room->localParticipant().lock()) {
  local_participant->publishTrack(track, options);
}

// Push one frame for every frame your camera produces.
while (true) {
  auto frame = livekit::VideoFrame::create(
      kWidth, kHeight, livekit::VideoBufferType::RGBA);

  // Copy kWidth * kHeight * 4 bytes of RGBA pixels from the
  // current camera frame into frame.data().

  source->captureFrame(frame);
}

