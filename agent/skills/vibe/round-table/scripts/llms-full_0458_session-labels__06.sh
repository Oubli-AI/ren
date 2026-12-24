curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels/${LABEL_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person or call back."
  }'

