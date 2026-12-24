curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "order-events",
    "url": "https://example.com/hooks/livekit",
    "filterParams": {
      "includeEvents": [
        "room_started",
        "room_finished"
      ]
    }
  }'

