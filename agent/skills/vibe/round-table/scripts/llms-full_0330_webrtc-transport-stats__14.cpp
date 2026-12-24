std::vector<RtcStats> stats = track->getStats().get();
for (const RtcStats& stat : stats) {
  const auto* inbound = std::get_if<RtcInboundRtpStats>(&stat.stats);
  if (!inbound || inbound->inbound.jitter_buffer_emitted_count == 0) continue;

  double avg_delay_ms = 1000.0 * inbound->inbound.jitter_buffer_delay /
                        inbound->inbound.jitter_buffer_emitted_count;
  std::cout << "Average buffering delay: " << avg_delay_ms << " ms\n";
}

