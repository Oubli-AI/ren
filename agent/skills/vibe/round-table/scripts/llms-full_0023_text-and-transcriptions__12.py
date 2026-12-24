from collections.abc import AsyncIterable
from livekit.agents import AgentSession, text_transforms


async def redact_emails(text: AsyncIterable[str]) -> AsyncIterable[str]:
    """Replace email addresses with 'email redacted'."""
    import re
    buffer = ""
    async for chunk in text:
        buffer += chunk
        # flush everything before the last potential partial email
        safe, _, tail = buffer.rpartition(" ")
        if safe:
            safe = re.sub(r"\S+@\S+\.\S+", "email redacted", safe)
            yield safe + " "
            buffer = tail
    if buffer:
        buffer = re.sub(r"\S+@\S+\.\S+", "email redacted", buffer)
        yield buffer


session = AgentSession(
    stt="assemblyai/assemblyai-stt-3-7-realtime-agent",
    llm="google/gemma-4-31b-it",
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
    tts_text_transforms=[
        "filter_markdown",
        redact_emails,
        text_transforms.replace({"ACME": "Acme Corp"}),
    ],
)

