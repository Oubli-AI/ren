bool isTeleopAllowed(const livekit::RemoteParticipant& participant) {
  const auto& attributes = participant.attributes();
  auto can_teleop = attributes.find("can_teleop");

  if (can_teleop == attributes.end()) {
    throw std::runtime_error("Missing permission attribute");
  }
  if (can_teleop->second == "true") {
    return true;
  }
  if (can_teleop->second == "false") {
    return false;
  }
  throw std::runtime_error(
      "Unsupported attribute value '" + can_teleop->second + "'");
}

