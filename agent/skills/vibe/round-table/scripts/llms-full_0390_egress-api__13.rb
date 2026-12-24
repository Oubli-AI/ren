require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

# to add and remove streams
lkapi.egress.update_stream(
  'egress-id',
  add_output_urls: ['rtmp://new-url'],
  remove_output_urls: ['rtmp://old-url']
)

