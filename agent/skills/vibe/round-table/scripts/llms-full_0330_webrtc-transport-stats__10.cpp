std::vector<RtcStats> stats = track->getStats().get();
for (const RtcStats& stat : stats) {
  const auto* inbound = std::get_if<RtcInboundRtpStats>(&stat.stats);
  if (!inbound) continue;
  std::cout << "Packets lost: " << inbound->received.packets_lost << "\n";
}

