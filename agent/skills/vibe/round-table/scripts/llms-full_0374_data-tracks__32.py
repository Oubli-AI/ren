@room.on("data_track_published")
def on_data_track_published(track: rtc.RemoteDataTrack):
    print(f"{track.publisher_identity} published '{track.info.name}'")

@room.on("data_track_unpublished")
def on_data_track_unpublished(sid: str):
    print(f"Data track {sid} was unpublished")

