curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/scenarios:generateFromSession" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "roomId": "RM_u52jUOHjoTIF"
  }'

