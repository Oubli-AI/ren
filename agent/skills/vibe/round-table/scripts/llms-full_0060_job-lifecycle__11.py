# Graceful shutdown with draining
session.shutdown(drain=True)

# Or immediate close
await session.aclose()

