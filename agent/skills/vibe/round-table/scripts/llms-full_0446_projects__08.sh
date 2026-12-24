curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "enableAnalytics": true,
    "enableUserDataRecording": true,
    "enablePiiRedaction": true
  }'

