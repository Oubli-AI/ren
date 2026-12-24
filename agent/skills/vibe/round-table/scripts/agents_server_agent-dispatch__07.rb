require "livekit"

room_name = "my-room"
agent_name = "test-agent"

lkapi = LiveKit::LiveKitAPI.new

dispatch = lkapi.agent_dispatch.create_dispatch(
  room_name,
  agent_name,
  metadata: '{"user_id": "12345"}',
  # deployment: "staging", # Optional; empty = production
)

puts "successfully dispatched agent #{dispatch.agent_name} to #{dispatch.room}"

