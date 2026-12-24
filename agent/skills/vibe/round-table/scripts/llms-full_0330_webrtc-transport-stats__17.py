stats = await track.get_stats()
for stat in stats:
    if stat.WhichOneof("stats") != "inbound_rtp":
        continue
    inbound = stat.inbound_rtp.inbound
    print(f"Freezes: {inbound.freeze_count} ({inbound.total_freeze_duration:.1f} s total)")

