stats = await track.get_stats()
for stat in stats:
    if stat.WhichOneof("stats") != "inbound_rtp":
        continue
    print("Packets lost: ", stat.inbound_rtp.received.packets_lost)

