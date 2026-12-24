livekit::ParticipantTrackPermission permission;
permission.participant_identity = "allowed-identity";
permission.allow_all = true;

if (auto lp = room->localParticipant().lock()) {
  lp->setTrackSubscriptionPermissions(false, {permission});
}
else
{
  std::cerr << "Failed to get local participant\n";
  return;
}

