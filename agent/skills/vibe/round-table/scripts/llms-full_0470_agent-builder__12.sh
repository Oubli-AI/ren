curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}:deploy" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'

