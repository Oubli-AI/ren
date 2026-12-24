import threading

from deepgram import DeepgramClient
from deepgram.core.events import EventType
from deepgram.speak.v2.types import SpeakV2Speak

# Reads DEEPGRAM_API_KEY from the environment.
client = DeepgramClient()

with client.speak.v2.connect(model="flux-haley-en") as connection:
    # Audio arrives as binary frames; control messages (SpeechStarted,
    # SpeechMetadata, ...) arrive as JSON.
    connection.on(EventType.MESSAGE, handle_message)
    connection.on(EventType.ERROR, handle_error)

    # start_listening() blocks, so run it on a background thread.
    threading.Thread(target=connection.start_listening, daemon=True).start()

    # Stream LLM tokens into the active turn as they arrive.
    for token in llm.stream(prompt):
        connection.send_speak(SpeakV2Speak(text=token))

    # Flush ends the turn: the server generates the remaining audio
    # and emits SpeechMetadata.
    connection.send_flush()
    connection.send_close()
