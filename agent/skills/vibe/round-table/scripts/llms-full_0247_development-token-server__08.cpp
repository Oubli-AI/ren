auto token_source = livekit::DevelopmentTokenSource::create("<your development token server id>");

livekit::TokenRequestOptions request_options;
request_options.agent_name = "my-agent";

const auto credentials = token_source->fetch(request_options).get();
if (!credentials) {
  std::cerr << "Failed to fetch credentials: " << credentials.error().message << "\n";
  return false;
}

livekit::Room room;
if (!room.connect(credentials.value().server_url, credentials.value().participant_token, livekit::RoomOptions())) {
  std::cerr << "Failed to connect to room\n";
  return false;
}
std::cout << "Connected to room: " << room.roomInfo().name << " (development token source)\n";

