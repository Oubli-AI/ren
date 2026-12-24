import os

from livekit.agents import JobContext


def resolve_openai_key() -> str:
    # Empty string means production.
    deployment = os.environ.get("LIVEKIT_AGENT_DEPLOYMENT", "")

    if deployment == "staging":
        return os.environ["STAGING_OPENAI_API_KEY"]
    if deployment == "dev":
        return os.environ["DEV_OPENAI_API_KEY"]
    return os.environ["OPENAI_API_KEY"]


async def entrypoint(ctx: JobContext):
    openai_key = resolve_openai_key()
    # ... configure your agent with openai_key

