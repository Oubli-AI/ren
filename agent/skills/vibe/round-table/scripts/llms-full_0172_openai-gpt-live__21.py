async def log_usage() -> None:
    # gpt-live reports its voice usage about once a minute, and the last of it only on close
    logger.info("usage: %s", session.usage)

ctx.add_shutdown_callback(log_usage)

