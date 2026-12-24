await portal.connect(url, token)   # join the room
await portal.disconnect()          # leave it
portal.close()                     # drop the native handle eagerly

