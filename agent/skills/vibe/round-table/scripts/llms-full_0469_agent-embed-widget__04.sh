curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/embed" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "enabled": true,
    "allowedOrigins": [
      "https://example.com",
      "https://*.example.com"
    ],
    "color": "#002cf2",
    "chatEnabled": true
  }'

