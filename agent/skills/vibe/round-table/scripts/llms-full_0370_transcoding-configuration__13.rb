require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

video_encoding_opts = LiveKit::Proto::IngressVideoEncodingOptions.new(
  video_codec: :H264_BASELINE,
  frame_rate: 30,
)
# add layers as array
video_encoding_opts.layers += [
  LiveKit::Proto::VideoLayer.new(
    quality: :HIGH,
    width: 1920,
    height: 1080,
    bitrate: 4_500_000,
  )
]
video_options = LiveKit::Proto::IngressVideoOptions.new(
  name: "track name",
  source: :CAMERA,
  options: video_encoding_opts,
)
audio_options = LiveKit::Proto::IngressAudioOptions.new(
  name: "track name",
  source: :MICROPHONE,
  options: LiveKit::Proto::IngressAudioEncodingOptions.new(
    audio_codec: :OPUS,
    bitrate: 64000,
    channels: 1,
  )
)
info = lkapi.ingress.create_ingress(:RTMP_INPUT,
  name: 'my-ingress',
  room_name: 'my-room',
  participant_identity: 'ingress',
  enable_transcoding: true,
  video: video_options,
  audio: audio_options,
)
puts info.ingress_id

