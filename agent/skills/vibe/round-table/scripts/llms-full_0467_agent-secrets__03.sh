curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/secrets" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "set": [
      {
        "name": "OPENAI_API_KEY",
        "value": "c2stZXhhbXBsZQ=="
      }
    ],
    "remove": [
      "LEGACY_API_KEY"
    ]
  }'

