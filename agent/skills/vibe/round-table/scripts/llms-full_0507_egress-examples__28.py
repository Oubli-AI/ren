from livekit import api

request = api.TrackCompositeEgressRequest(
    room_name="my-room",
    audio_track_id="TR_AUDIO_TRACK_ID",
    video_track_id="TR_VIDEO_TRACK_ID",
    preset=api.EncodingOptionsPreset.H264_720P_30,
    # a placeholder RTMP output is needed to ensure stream urls can be added to it later
    stream_outputs=[api.StreamOutput(
        protocol=api.StreamProtocol.RTMP,
        urls=[],
    )],
    segment_outputs=[api.SegmentedFileOutput(
        filename_prefix="my-output",
        playlist_name="my-playlist.m3u8",
        live_playlist_name="my-live-playlist.m3u8",
        segment_duration=2,
        s3=api.S3Upload(
            bucket="my-bucket",
            region="",
            access_key="",
            secret="",
            force_path_style=True,
        ),
    )],
)
async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_track_composite_egress(request)

    # add new output URL to the stream
    await lkapi.egress.update_stream(api.UpdateStreamRequest(
        egress_id=info.egress_id,
        add_output_urls=["rtmp://new-server.com/live/stream-key"],
    ))

    # remove an output URL from the stream
    await lkapi.egress.update_stream(api.UpdateStreamRequest(
        egress_id=info.egress_id,
        remove_output_urls=["rtmp://new-server.com/live/stream-key"],
    ))

