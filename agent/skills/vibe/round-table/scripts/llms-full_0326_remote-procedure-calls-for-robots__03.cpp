if (auto lp = room->localParticipant().lock()) {
  lp->registerRpcMethod(
      "move_to",
      [](const livekit::RpcInvocationData& data)
          -> std::optional<std::string> {
        std::cout << "'" << data.caller_identity
                  << "' invoked move_to with '"
                  << data.payload << "'\n";

        if (!my_model.moveTo(data.payload)) {
          return std::nullopt;
        }

        // No response payload is needed.
        return "";
      });
} else {
  std::cerr << "Failed to get local participant\n";
  return;
}

