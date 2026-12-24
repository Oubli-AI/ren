obs.record_to(sink, max_queued_frames=64, metrics_interval_s=1.0)
obs.stop_recording()   # or disconnect(): writes what's queued, then closes the sink

obs.metrics().observer   # recording, frames_written, frames_dropped, queued

