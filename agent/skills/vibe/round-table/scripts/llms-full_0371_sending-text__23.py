import asyncio
from livekit import rtc

# Store active tasks to prevent garbage collection
_active_tasks = set()

async def async_handle_text_stream(reader, participant_identity):
    info = reader.info

    print(
        f'Text stream received from {participant_identity}\n'
        f'  Topic: {info.topic}\n'
        f'  Timestamp: {info.timestamp}\n'
        f'  ID: {info.stream_id}\n'
        f'  Size: {info.size}'  # Optional, only available if the stream was sent with `send_text`
    )

    # A reader can only be consumed once. Process the chunks as they arrive, as
    # here, or call `reader.read_all()` to get the whole message in a single call.
    try:
        async for chunk in reader:
            print(f"Next chunk: {chunk}")
    except rtc.StreamError as e:
        # A read can fail partway through, for example if the sender aborts the
        # stream or this client fully reconnects.
        print(f"Text stream {info.stream_id} failed: {e}")

def handle_text_stream(reader, participant_identity):
    task = asyncio.create_task(async_handle_text_stream(reader, participant_identity))
    _active_tasks.add(task)
    task.add_done_callback(lambda t: _active_tasks.remove(t))

room.register_text_stream_handler(
    "my-topic",
    handle_text_stream
)

