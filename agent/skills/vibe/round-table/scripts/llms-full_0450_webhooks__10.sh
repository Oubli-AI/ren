curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks/${WEBHOOK_ID}:test" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "event": "room_started"
  }'

