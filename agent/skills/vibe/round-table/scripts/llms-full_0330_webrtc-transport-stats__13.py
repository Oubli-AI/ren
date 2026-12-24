stats = await track.get_stats()
for stat in stats:
    if stat.WhichOneof("stats") != "inbound_rtp":
        continue
    inbound = stat.inbound_rtp.inbound
    if inbound.jitter_buffer_emitted_count == 0:
        continue

    avg_delay_ms = 1000 * inbound.jitter_buffer_delay / inbound.jitter_buffer_emitted_count
    print(f"Average buffering delay: {avg_delay_ms:.1f} ms")

