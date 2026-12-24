% curl -X POST https://<your-livekit-host>/twirp/livekit.Egress/StartEgress \
        -H 'Authorization: Bearer <livekit-access-token>' \
        -H 'Content-Type: application/json' \
        -d '{"room_name": "your-room", "template": {"layout": "grid"}, "outputs": [{"segments": {"filename_prefix": "your-hls-playlist", "playlist_name": "your-hls-playlist.m3u8"}}], "storage": {"s3": {"access_key": "<key>", "secret": "<secret>", "bucket": "<bucket>", "region": "<bucket-region>"}}}'

