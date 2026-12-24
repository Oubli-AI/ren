metadata = rtc.FrameMetadata()
metadata.user_timestamp = capture_time_us  # wall-clock microseconds
metadata.frame_id = frame_id               # numeric identifier

source.capture_frame(frame, timestamp_us=timestamp_us, metadata=metadata)

