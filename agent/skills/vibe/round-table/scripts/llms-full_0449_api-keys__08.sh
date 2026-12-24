curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/tokens" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "grants": {
      "identity": "caller-4821",
      "name": "Alex Rivera",
      "video": {
        "room": "support-4821",
        "roomJoin": true,
        "canPublish": true,
        "canSubscribe": true
      }
    },
    "ttlSeconds": 3600
  }'

