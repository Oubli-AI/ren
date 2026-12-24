curl -X POST "https://api.livekit.cloud/v0/project-invites/${INVITE_TOKEN}:answer" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "accept": true
  }'

