curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs/${SIMULATION_RUN_ID}:cancel" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

