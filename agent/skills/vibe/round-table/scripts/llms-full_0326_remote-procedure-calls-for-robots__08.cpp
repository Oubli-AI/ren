try {
  if (auto lp = room->localParticipant().lock()) {
    // Returns only once the robot's handler returns, meaning the
    // robot has finished moving to the ball or failed trying.
    lp->performRpc("robot", "move_to", "red bouncy ball");
    std::cout << "Policy executed successfully\n";
  }
} catch (const livekit::RpcError& error) {
  std::cerr << "Failed to execute policy: " << error.what() << "\n";
}

