curl -X POST "https://api.livekit.cloud/v0/projects" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "workspaceId": "wo_72j408f3kqn",
    "name": "acme-prod",
    "userDataRegion": "us",
    "isPrivate": true
  }'

