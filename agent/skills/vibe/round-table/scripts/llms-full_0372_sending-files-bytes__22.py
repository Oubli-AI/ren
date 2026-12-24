import asyncio
import os
from livekit import rtc

# Store active tasks to prevent garbage collection
_active_tasks = set()

async def async_handle_byte_stream(reader, participant_identity):
    info = reader.info

    # `info.name` is chosen by the sender, so use only the final path segment
    # rather than writing wherever the sender points you.
    path = os.path.basename(info.name)

    # Read the stream to a file
    try:
        with open(path, mode="wb") as f:
            async for chunk in reader:
                f.write(chunk)
    except rtc.StreamError as e:
        # A read can fail partway through, for example if the sender aborts the
        # stream or this client fully reconnects. Discard the partial file.
        os.remove(path)
        print(f"Byte stream {info.stream_id} failed: {e}")
        return

    print(
        f'File "{info.name}" received from {participant_identity}\n'
        f'  Topic: {info.topic}\n'
        f'  Timestamp: {info.timestamp}\n'
        f'  ID: {info.stream_id}\n'
        f'  Size: {info.size}'  # Optional, only available if the stream was sent with `send_file`
    )

def handle_byte_stream(reader, participant_identity):
    task = asyncio.create_task(async_handle_byte_stream(reader, participant_identity))
    _active_tasks.add(task)
    task.add_done_callback(lambda t: _active_tasks.remove(t))

room.register_byte_stream_handler(
    "my-topic",
    handle_byte_stream
)

