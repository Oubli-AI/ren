auto robot = room->remoteParticipant("robot-1").lock();
if (!robot) {
  std::cerr << "Robot has not joined the room\n";
  return;
}

const auto& attributes = robot->attributes();
auto state = attributes.find("operation_state");
if (state == attributes.end()) {
  std::cerr << "Robot has not published its state\n";
  return;
}

std::cout << "Initial robot state: " << state->second << "\n";

