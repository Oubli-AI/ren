curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:rollback" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "version": "Lw6yBn3HcZ9d"
  }'

