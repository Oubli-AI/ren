curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/members/${USER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "role": 2
  }'

