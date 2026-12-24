from livekit.portal.recording import RrdSink

obs.record_to(RrdSink("data/sessions", jpeg_quality=95))   # 0 stores frames uncompressed
# writes data/sessions/<session>-<UTC start>.rrd

