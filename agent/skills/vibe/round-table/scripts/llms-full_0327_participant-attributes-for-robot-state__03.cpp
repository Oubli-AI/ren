// Updating attribute when state changes.
if (auto lp = room->localParticipant().lock()) {
  lp->setAttributes({{"operation_state", "charging"}});
} else {
  std::cerr << "Failed to get local participant\n";
  return;
}

