curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels/${LABEL_ID}:undelete" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

