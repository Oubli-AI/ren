require 'livekit'

token = LiveKit::AccessToken.new(api_key: 'yourkey', api_secret: 'yoursecret')
token.identity = 'participant-identity'

token.video_grant=(LiveKit::VideoGrant.new(roomJoin: true,
                                           room: 'my-room',
                                           canSubscribe: true,
                                           canPublish: false,
                                           canPublishData: false))

puts token.to_jwt

