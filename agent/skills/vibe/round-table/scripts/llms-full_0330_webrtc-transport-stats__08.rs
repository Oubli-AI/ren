let stats = track.get_stats().await?;
for stat in &stats {
    let RtcStats::InboundRtp(inbound) = stat else { continue };
    println!("Packets lost: {}", inbound.received.packets_lost);
}

