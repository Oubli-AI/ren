@room.on("data_track_published")
def on_data_track_published(track: rtc.RemoteDataTrack):
    if track.info.name != "rgb_sensor":
        return
    asyncio.create_task(handle_rgb_track(track))


async def handle_rgb_track(track: rtc.RemoteDataTrack):
    stream = track.subscribe()
    async for frame in stream:
        if len(frame.payload) != 3 or frame.user_timestamp is None:
            print("Unexpected frame format")
            continue
        rgb = tuple(frame.payload)

        print(f"Reading @ T{frame.user_timestamp}: {rgb}")
        # Example output: "Reading @ T180000: (255, 36, 124)"

