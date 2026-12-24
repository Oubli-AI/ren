#include "livekit/video_stream.h"

auto stream = livekit::VideoStream::fromTrack(video_track, {});

livekit::VideoFrameEvent event;
while (stream->read(event)) {
    if (!event.metadata) {
        continue;
    }
    if (event.metadata->user_timestamp_us) {
        // Compare against the local clock to measure latency.
    }
    if (event.metadata->frame_id) {
        // Detect gaps in the frame sequence.
    }
}

