from typing import Union

from deepgram import DeepgramClient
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

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)

with client.speak.v2.connect(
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
    connection.start_listening()

    # Send text to be converted to speech
    connection.send_speak(SpeakV2Speak(text="Hello, world!"))

    # Send control messages
    connection.send_flush()
    connection.send_close()

