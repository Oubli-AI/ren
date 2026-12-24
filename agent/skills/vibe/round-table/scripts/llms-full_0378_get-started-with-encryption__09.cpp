// 1. Initialize key provider options with a shared key.
const std::string your_secure_key = "yourSecureKey";

livekit::KeyProviderOptions key_provider_options;
key_provider_options.shared_key = std::vector<std::uint8_t>(your_secure_key.begin(), your_secure_key.end());

// 2. Configure room options with E2EE.
livekit::E2EEOptions e2ee_options;
e2ee_options.key_provider_options = key_provider_options;

livekit::RoomOptions room_options;
room_options.encryption = e2ee_options;

// 3. Create the room.
livekit::Room room;

// 4. Connect to the room with E2EE options.
if (!room.connect(url, token, room_options)) {
  std::cerr << "Failed to connect to the LiveKit room\n";
  throw std::runtime_error("failed to connect to LiveKit room");
}

// 5. Enable E2EE for all local tracks.
if (auto e2ee_manager = room.e2eeManager().lock()) {
  e2ee_manager->setEnabled(true);
}
else
{
  std::cerr << "Failed to initialize E2EE manager\n";
  throw std::runtime_error("failed to initialize E2EE manager");
}

