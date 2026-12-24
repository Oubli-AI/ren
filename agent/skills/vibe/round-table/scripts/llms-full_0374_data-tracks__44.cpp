const auto callback_id = room->addOnDataFrameCallback(
    "sensor-publisher", "my_sensor_data",
    [](const std::vector<std::uint8_t>& payload, std::optional<std::uint64_t> /*user_timestamp*/) {
      std::cout << "Received frame with " << payload.size() << " bytes\n";
    });

// Later, when you no longer want frames from this data track:
room->removeOnDataFrameCallback(callback_id);

