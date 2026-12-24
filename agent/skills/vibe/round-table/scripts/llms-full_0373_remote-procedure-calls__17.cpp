try {
  if (auto lp = room->localParticipant().lock()) {
    const std::string response = lp->performRpc("recipient-identity", "greet", "Hello from RPC!");
    std::cout << "RPC response: " << response << "\n";
  }
  else
  {
    std::cerr << "Failed to get local participant\n";
    return;
  }
} catch (const livekit::RpcError& error) {
  std::cerr << "RPC call failed: " << error.what() << "\n";
}

