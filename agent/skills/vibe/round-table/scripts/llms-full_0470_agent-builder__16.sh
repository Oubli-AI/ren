curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}/secrets" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "set": [
      {
        "name": "ORDERS_API_KEY",
        "value": "c2stZXhhbXBsZQ=="
      }
    ]
  }'

