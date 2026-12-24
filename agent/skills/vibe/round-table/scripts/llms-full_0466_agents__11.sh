curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:promote" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "sourceDeployment": "staging"
  }'

