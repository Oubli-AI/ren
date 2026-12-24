import asyncio
from typing import Union

from deepgram import AsyncDeepgramClient
from deepgram.core.events import EventType
from deepgram.speak.v2.types import (
    SpeakV2Speak,
    SpeakV2Connected,
    SpeakV2SpeechStarted,
    SpeakV2SpeechMetadata,
    SpeakV2Flushed,
    SpeakV2SessionMetadata,
    SpeakV2Warning,
    SpeakV2Error,
)

SpeakV2Response = Union[
    bytes,
    SpeakV2Connected,
    SpeakV2SpeechStarted,
    SpeakV2SpeechMetadata,
    SpeakV2Flushed,
    SpeakV2SessionMetadata,
    SpeakV2Warning,
    SpeakV2Error,
]

client = AsyncDeepgramClient(
    api_key="YOUR_API_KEY",
)

async def main():
    async with client.speak.v2.connect(
        model="flux-alexis-en",
        encoding="linear16",
        sample_rate="24000"
    ) as connection:
        def on_message(message: SpeakV2Response) -> None:
            if isinstance(message, bytes):
                print("Received audio event")
            else:
                msg_type = getattr(message, "type", "Unknown")
                print(f"Received {msg_type} event")

        connection.on(EventType.OPEN, lambda _: print("Connection opened"))
        connection.on(EventType.MESSAGE, on_message)
        connection.on(EventType.CLOSE, lambda _: print("Connection closed"))
        connection.on(EventType.ERROR, lambda error: print(f"Caught: {error}"))

        # Start listening
        await connection.start_listening()

        # Send text to be converted to speech
        await connection.send_speak(SpeakV2Speak(text="Hello, world!"))

        # Send control messages
        await connection.send_flush()
        await connection.send_close()

asyncio.run(main())

