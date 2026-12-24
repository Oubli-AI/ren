curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs/${SIMULATION_RUN_ID}:confirmSourceUpload" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "codeEntrypoint": "agent.py"
  }'

