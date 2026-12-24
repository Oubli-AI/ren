# app/controllers/token_controller.rb
require 'livekit'

class TokenController < ApplicationController
  # In an API-only app, remove this line.
  skip_before_action :verify_authenticity_token

  # TODO: Replace with the names of the agents that a client can dispatch.
  ALLOWED_AGENTS = ['my-agent'].freeze

  def create
    begin
      user = authenticate
      return render json: { error: 'Unauthorized' }, status: 401 unless user

      api_key = ENV['LIVEKIT_API_KEY']
      api_secret = ENV['LIVEKIT_API_SECRET']
      server_url = ENV['LIVEKIT_URL']

      unless api_key && api_secret && server_url
        return render json: { error: 'Server configuration error' }, status: 500
      end

      # Check that the user can join the requested room. Without a room name, create a new room.
      requested_room = params[:room_name] if params[:room_name].is_a?(String)
      if requested_room.present? && !can_join_room?(user, requested_room)
        return render json: { error: 'Forbidden' }, status: 403
      end
      room_name = requested_room.presence || "room-#{SecureRandom.uuid}"

      token = LiveKit::AccessToken.new(
        api_key: api_key,
        api_secret: api_secret
      )

      # The identity comes from the authenticated user, not from the request.
      token.identity = user.id.to_s

      # The client sets these values. Don't use them for roles or permissions.
      token.name = params[:participant_name] || user.name
      token.metadata = params[:participant_metadata] if params[:participant_metadata]
      token.attributes = params[:participant_attributes].to_unsafe_h if params[:participant_attributes]

      token.video_grant = LiveKit::VideoGrant.from_hash(
        roomJoin: true,
        room: room_name,
        canPublish: true,
        canSubscribe: true
      )

      # Validate `room_config`. Copy only the fields that your app allows.
      agent = params.dig(:room_config, :agents, 0)
      if agent
        unless ALLOWED_AGENTS.include?(agent[:agent_name])
          return render json: { error: 'Agent not allowed' }, status: 400
        end
        # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
        if agent[:deployment].present?
          return render json: { error: 'Deployment not allowed' }, status: 400
        end
        token.room_config = LiveKit::Proto::RoomConfiguration.new(
          agents: [
            LiveKit::Proto::RoomAgentDispatch.new(
              agent_name: agent[:agent_name],
              # The client sets the agent metadata. Handle it as user input in your agent.
              metadata: agent[:metadata].to_s
            )
          ]
        )
      end

      participant_token = token.to_jwt

      render json: {
        server_url: server_url,
        participant_token: participant_token
      }, status: 201
    rescue => e
      Rails.logger.error "Token generation error: #{e.message}"
      Rails.logger.error e.backtrace.join("\n")
      render json: { error: 'Failed to generate token' }, status: 500
    end
  end

  private

  # TODO: Replace with the authentication for your app. Return the user for a valid
  # request, or nil. This placeholder rejects every request.
  def authenticate
    nil
  end

  # TODO: Replace with the rule for which rooms a user can join.
  # This placeholder denies every room.
  def can_join_room?(user, room_name)
    false
  end
end

