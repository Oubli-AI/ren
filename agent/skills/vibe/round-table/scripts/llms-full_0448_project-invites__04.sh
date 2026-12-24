curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/invites" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dev@example.com",
    "role": 2
  }'

