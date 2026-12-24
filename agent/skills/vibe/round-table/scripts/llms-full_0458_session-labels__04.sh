curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "SESSION_LABEL_KIND_OUTCOME",
    "name": "Resolved",
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person.",
    "agents": [
      "support-agent"
    ],
    "rating": "SESSION_LABEL_RATING_GOOD"
  }'

