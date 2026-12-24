# server.rb
require 'livekit'
require 'sinatra'
require 'json'
require 'securerandom'

set :port, 3000

# TODO: Replace with the names of the agents that a client can dispatch.
ALLOWED_AGENTS = ['my-agent'].freeze

User = Struct.new(:id, :name)

# TODO: Before you deploy, replace this with the authentication for your app.
# Return the user for a valid request, or nil.
# This placeholder accepts every request as a new user.
def authenticate(request)
  User.new("quickstart-#{SecureRandom.uuid}", 'quickstart-username')
end

# TODO: Before you deploy, replace this with the rule for which
# rooms a user can join. This placeholder allows every room.
def can_join_room?(user, room_name)
  true
end

def create_token(user, room_name, body)
  token = LiveKit::AccessToken.new(api_key: ENV['LIVEKIT_API_KEY'], api_secret: ENV['LIVEKIT_API_SECRET'])
  token.video_grant = LiveKit::VideoGrant.new(roomJoin: true, room: room_name)

  # The identity comes from the authenticated user, not from the request.
  token.identity = user.id.to_s

  # The client sets these values. Don't use them for roles or permissions.
  token.name = body['participant_name'] || user.name
  token.metadata = body['participant_metadata'] if body['participant_metadata']
  token.attributes = body['participant_attributes'] if body['participant_attributes']

  # Validate `room_config`. Copy only the fields that your app allows.
  agent = body.dig('room_config', 'agents', 0)
  if agent
    halt 400, JSON.generate(error: 'Agent not allowed') unless ALLOWED_AGENTS.include?(agent['agent_name'])
    # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
    halt 400, JSON.generate(error: 'Deployment not allowed') unless agent['deployment'].to_s.empty?
    token.room_config = LiveKit::Proto::RoomConfiguration.new(
      agents: [
        LiveKit::Proto::RoomAgentDispatch.new(
          agent_name: agent['agent_name'],
          # The client sets the agent metadata. Handle it as user input in your agent.
          metadata: agent['metadata'].to_s
        )
      ]
    )
  end

  token.to_jwt
end

post '/getToken' do
  content_type :json

  user = authenticate(request)
  halt 401, JSON.generate(error: 'Unauthorized') unless user

  body_text = request.body.read
  body = body_text.empty? ? {} : JSON.parse(body_text)
  body = {} unless body.is_a?(Hash)

  # Check that the user can join the requested room. Without a room name, create a new room.
  requested_room = body['room_name'].is_a?(String) ? body['room_name'] : ''
  if !requested_room.empty? && !can_join_room?(user, requested_room)
    halt 403, JSON.generate(error: 'Forbidden')
  end
  room_name = requested_room.empty? ? "room-#{SecureRandom.uuid}" : requested_room

  status 201
  JSON.generate(server_url: ENV['LIVEKIT_URL'], participant_token: create_token(user, room_name, body))
end

