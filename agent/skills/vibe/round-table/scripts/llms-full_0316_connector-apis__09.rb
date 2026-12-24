require 'livekit'

# Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment
lkapi = LiveKit::LiveKitAPI.new
# Access the connector service via lkapi.connector

