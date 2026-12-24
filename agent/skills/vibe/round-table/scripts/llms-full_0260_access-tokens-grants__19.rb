require 'livekit'

token = LiveKit::AccessToken.new(api_key: 'yourkey', api_secret: 'yoursecret')
token.identity = 'participant-identity'
token.name = 'participant-name'

token.video_grant=(LiveKit::VideoGrant.new(roomJoin: true,
                                           room: 'room-name'))
token.room_config=(LiveKit::Proto::RoomConfiguration.new(
    max_participants: 10,
    agents: [LiveKit::Proto::RoomAgentDispatch.new(
      agent_name: "my-agent",
      metadata: "test-metadata",
    )]
  )
)

puts token.to_jwt

