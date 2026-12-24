curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/recording-url" \
  -G \
  --data-urlencode "fileType=RECORDING_FILE_TYPE_AUDIO" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

