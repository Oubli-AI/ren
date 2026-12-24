let stats = track.get_stats().await?;
for stat in &stats {
    let RtcStats::InboundRtp(inbound) = stat else { continue };
    if inbound.inbound.jitter_buffer_emitted_count == 0 { continue };

    let avg_delay_ms = 1000.0 * inbound.inbound.jitter_buffer_delay
        / inbound.inbound.jitter_buffer_emitted_count as f64;
    println!("Average buffering delay: {avg_delay_ms:.1} ms");
}

