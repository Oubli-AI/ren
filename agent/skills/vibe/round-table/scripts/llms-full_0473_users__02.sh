curl -X GET "https://api.livekit.cloud/v0/users" \
  -G \
  --data-urlencode "projectId=$PROJECT_ID" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

