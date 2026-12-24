curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/keys" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Server-side token minting",
    "isServiceAccount": true
  }'

