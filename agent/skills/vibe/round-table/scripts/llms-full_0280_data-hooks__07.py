# ctx is the JobContext from your entrypoint function
async def log_usage():
    for usage in session.usage.model_usage:
        print(f"{usage.provider}/{usage.model}: {usage}")

ctx.add_shutdown_callback(log_usage)

