curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs:counts" \
  -G \
  --data-urlencode "startTime=$START_TIME" \
  --data-urlencode "endTime=$END_TIME" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

