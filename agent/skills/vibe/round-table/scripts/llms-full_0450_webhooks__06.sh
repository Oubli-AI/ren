curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks/${WEBHOOK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/hooks/livekit/v2"
  }'

