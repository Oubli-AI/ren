curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "agentName": "support-agent",
    "numSimulations": 12,
    "mode": "SIMULATION_MODE_AUDIO",
    "concurrency": 4
  }'

