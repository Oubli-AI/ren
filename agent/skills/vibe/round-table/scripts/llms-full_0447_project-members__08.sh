curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/members/${USER_ID}" \
  -G \
  --data-urlencode "confirmedNumKeys=1" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

