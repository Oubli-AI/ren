require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
lkapi.egress.start_egress(
  web: LiveKit::Proto::WebSource.new(
    url: 'https://my-page.com/scene',
    await_start_signal: true
  ),
  outputs: LiveKit::Proto::Output.new(
    stream: LiveKit::Proto::StreamOutput.new(
      protocol: LiveKit::Proto::StreamProtocol::RTMP,
      urls: ['rtmps://live.example.com/live/stream-key']
    )
  )
)

