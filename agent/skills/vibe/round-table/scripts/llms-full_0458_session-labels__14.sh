curl -X PUT "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-label-settings" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "settings": {
      "minDuration": "30s",
      "tagsNone": [
        "test-call"
      ]
    }
  }'

