require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
lkapi.egress.start_egress(
  room_name: 'my-room',
  media: LiveKit::Proto::MediaSource.new(
    audio: LiveKit::Proto::AudioConfig.new(
      routes: [
        LiveKit::Proto::AudioRoute.new(
          participant_kind: LiveKit::Proto::ParticipantInfo::Kind::AGENT,
          channel: LiveKit::Proto::AudioChannel::AUDIO_CHANNEL_LEFT
        ),
        LiveKit::Proto::AudioRoute.new(
          participant_kind: LiveKit::Proto::ParticipantInfo::Kind::STANDARD,
          channel: LiveKit::Proto::AudioChannel::AUDIO_CHANNEL_RIGHT
        )
      ]
    )
  ),
  outputs: LiveKit::Proto::Output.new(
    file: LiveKit::Proto::FileOutput.new(
      file_type: LiveKit::Proto::EncodedFileType::OGG,
      filepath: 'conversation.ogg'
    )
  ),
  storage: LiveKit::Proto::StorageConfig.new(
    s3: LiveKit::Proto::S3Upload.new(bucket: 'my-bucket')
  )
)

