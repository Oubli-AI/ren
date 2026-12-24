room->setOnVideoFrameCallback(
    "robot", "front_camera",
    [](const livekit::VideoFrame& frame, std::int64_t timestamp_us) {
      // Render the frame, run inference, or save it.
      // The pixels are in frame.data().
      std::cout << frame.width() << "x" << frame.height() << "\n";
    });

// Later, when you no longer want frames from this track:
room->clearOnVideoFrameCallback("robot", "front_camera");

