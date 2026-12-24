require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
lkapi.egress.start_egress(
  room_name: 'my-room',
  template: LiveKit::Proto::TemplateSource.new(layout: 'grid'),
  outputs: LiveKit::Proto::Output.new(
    file: LiveKit::Proto::FileOutput.new(
      file_type: LiveKit::Proto::EncodedFileType::MP4,
      filepath: 'my-room.mp4'
    )
  ),
  storage: LiveKit::Proto::StorageConfig.new(
    s3: LiveKit::Proto::S3Upload.new(
      bucket: 'my-bucket',
      region: '',
      access_key: '',
      secret: ''
    )
  )
)

