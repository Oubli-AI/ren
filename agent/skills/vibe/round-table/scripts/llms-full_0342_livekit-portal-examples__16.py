portal.now_us()                      # current time on the robot's clock
portal.on_time_synced(lambda: ...)   # fires on the first sync, and after each resync

m = portal.metrics().time_sync
m.synced, m.offset_us, m.uncertainty_us

