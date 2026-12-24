std::vector<RtcStats> stats = track->getStats().get();
for (const RtcStats& stat : stats) {
  const auto* inbound = std::get_if<RtcInboundRtpStats>(&stat.stats);
  if (!inbound) continue;
  std::cout << "Freezes: " << inbound->inbound.freeze_count << " ("
            << inbound->inbound.total_freeze_duration << " s total)\n";
}

