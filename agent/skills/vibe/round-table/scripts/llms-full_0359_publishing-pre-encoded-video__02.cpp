#include "livekit/encoded_video_source.h"
#include "livekit/livekit.h"

#include <memory>
#include <utility>

constexpr int kWidth = 1920;
constexpr int kHeight = 1080;

auto source = std::make_shared<livekit::EncodedVideoSource>(
    livekit::VideoCodec::H264, kWidth, kHeight);

auto local_participant = room->localParticipant().lock();
if (!local_participant) {
  return;
}

// This helper selects the pre-encoded backend, matches the source codec,
// and disables simulcast.
auto track = local_participant->publishVideoTrack(
    "camera", source, livekit::TrackSource::SOURCE_CAMERA);

while (true) {
  // Read one complete access unit from your encoder.
  auto access_unit = nextAccessUnit();

  livekit::EncodedVideoSource::Frame frame;
  frame.data = std::move(access_unit.data);
  frame.is_keyframe = access_unit.is_keyframe;
  frame.timestamp_us = access_unit.timestamp_us;

  if (!source->captureFrame(frame)) {
    // The source did not accept this frame.
    continue;
  }

  const auto feedback = source->takeFeedback();
  if (feedback.keyframe_requested) {
    // Ask your encoder to produce a key frame.
  }
  if (feedback.rate_control) {
    // Update your encoder with target_bitrate_bps and framerate_fps.
  }
}

