const auto callback_id = room->addOnDataFrameCallback(
    "robot", "rgb_sensor",
    [](const std::vector<std::uint8_t>& payload,
       std::optional<std::uint64_t> user_timestamp) {
      if (payload.size() != 3 || !user_timestamp) {
        std::cerr << "Unexpected frame format\n";
        return;
      }

      std::cout << "Reading @ T" << *user_timestamp << ": ["
                << static_cast<int>(payload[0]) << ", "
                << static_cast<int>(payload[1]) << ", "
                << static_cast<int>(payload[2]) << "]\n";
      // Example output: "Reading @ T180000: [255, 36, 124]"
    });

// Later, when you no longer want frames from this data track:
room->removeOnDataFrameCallback(callback_id);

