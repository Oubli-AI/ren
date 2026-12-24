import asyncio

from livekit import rtc


@room.on("track_subscribed")
def on_track_subscribed(
    track: rtc.Track,
    publication: rtc.RemoteTrackPublication,
    participant: rtc.RemoteParticipant,
):
    if track.kind != rtc.TrackKind.KIND_VIDEO:
        return
    if track.name != "front_camera":
        return
    asyncio.create_task(handle_video_track(track))


async def handle_video_track(track: rtc.Track):
    stream = rtc.VideoStream(track)
    async for event in stream:
        frame = event.frame
        # Render the frame, run inference, or save it.
        # The pixels are in frame.data.
        print(f"{frame.width}x{frame.height}")
    await stream.aclose()

