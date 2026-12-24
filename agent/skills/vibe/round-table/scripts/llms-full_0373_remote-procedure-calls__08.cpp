if (auto lp = room->localParticipant().lock()) {
  lp->registerRpcMethod(
      "greet",
      [](const livekit::RpcInvocationData& data) -> std::optional<std::string> {
        std::cout << "Received greeting from " << data.caller_identity << ": " << data.payload << "\n";

        if (data.payload.empty()) {
          return std::nullopt;
        }

        return "Hello, " + data.caller_identity + "!";
      });
}
else
{
  std::cerr << "Failed to get local participant\n";
  return;
}

