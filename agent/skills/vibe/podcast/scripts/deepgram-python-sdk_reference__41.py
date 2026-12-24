import threading
from typing import Union

from deepgram import DeepgramClient
from deepgram.core.events import EventType
from deepgram.listen.v1.types import (
    ListenV1Configure,
    ListenV1ConfigureFailure,
    ListenV1ConfigureSuccess,
    ListenV1Error,
    ListenV1Results,
    ListenV1Metadata,
    ListenV1UtteranceEnd,
    ListenV1SpeechStarted,
)

ListenV1Response = Union[ListenV1Error, ListenV1ConfigureFailure, ListenV1ConfigureSuccess, ListenV1Results, ListenV1Metadata, ListenV1UtteranceEnd, ListenV1SpeechStarted]

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)

configure_response = threading.Event()
configure_applied = threading.Event()

with client.listen.v1.connect(model="nova-3") as connection:
    def on_message(message: ListenV1Response) -> None:
        if isinstance(message, ListenV1ConfigureSuccess):
            print(f"Configure applied: {message.keyterms or []}")
            configure_applied.set()
            configure_response.set()
        elif isinstance(message, ListenV1ConfigureFailure):
            print(f"Configure rejected ({message.code}): {message.description}")
            configure_response.set()
        else:
            msg_type = getattr(message, "type", "Unknown")
            print(f"Received {msg_type} event")

    connection.on(EventType.OPEN, lambda _: print("Connection opened"))
    connection.on(EventType.MESSAGE, on_message)
    connection.on(EventType.CLOSE, lambda _: print("Connection closed"))
    connection.on(EventType.ERROR, lambda error: print(f"Caught: {error}"))

    listener = threading.Thread(target=connection.start_listening, daemon=True)
    listener.start()

    # Send audio data (raw bytes)
    connection.send_media(audio_bytes)

    # Send control messages
    connection.send_keep_alive()
    connection.send_configure(ListenV1Configure(keyterms=["Deepgram"], features={"numerals": True}))
    if not configure_response.wait(5):
        raise TimeoutError("The server did not acknowledge the Configure message within 5 seconds")
    if not configure_applied.is_set():
        raise RuntimeError("The server rejected the Configure message")
    connection.send_finalize()
    connection.send_close_stream()
    listener.join()

