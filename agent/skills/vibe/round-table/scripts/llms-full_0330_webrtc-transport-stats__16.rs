let stats = track.get_stats().await?;
for stat in &stats {
    let RtcStats::InboundRtp(inbound) = stat else { continue };
    println!(
        "Freezes: {} ({:.1} s total)",
        inbound.inbound.freeze_count,
        inbound.inbound.total_freeze_duration,
    );
}

