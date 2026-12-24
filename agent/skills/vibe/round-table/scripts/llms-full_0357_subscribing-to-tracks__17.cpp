room.setOnAudioFrameCallback("participant-identity", "microphone-track",
                             [](const livekit::AudioFrame& frame) {
                               // Process PCM samples from frame.
                             });

room.setOnVideoFrameCallback("participant-identity", "camera-track",
                             [](const livekit::VideoFrame& frame, std::int64_t timestamp_us) {
                               // Render or process the decoded video frame.
                             });

