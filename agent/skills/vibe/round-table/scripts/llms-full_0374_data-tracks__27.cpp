const auto callback_id = room->addOnDataFrameCallback(
    "sensor-publisher", "my_sensor_data",
    [](const std::vector<std::uint8_t>& /*payload*/, std::optional<std::uint64_t> user_timestamp) {
      if (!user_timestamp) {
        return;
      }

      const auto now_us = static_cast<std::uint64_t>(
          std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::system_clock::now().time_since_epoch())
              .count());
      std::cout << "Latency: " << (now_us - *user_timestamp) << "us\n";
    });

// Later, when you no longer want frames:
room->removeOnDataFrameCallback(callback_id);

