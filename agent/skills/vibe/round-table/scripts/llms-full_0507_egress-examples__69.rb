require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
lkapi.egress.start_egress(
  room_name: 'my-room',
  media: LiveKit::Proto::MediaSource.new(video_track_id: 'TR_VIDEO_TRACK_ID'),
  preset: LiveKit::Proto::EncodingOptionsPreset::PASSTHROUGH,
  outputs: LiveKit::Proto::Output.new(
    file: LiveKit::Proto::FileOutput.new(filepath: 'my-track')
  ),
  storage: LiveKit::Proto::StorageConfig.new(
    s3: LiveKit::Proto::S3Upload.new(bucket: 'my-bucket')
  )
)

