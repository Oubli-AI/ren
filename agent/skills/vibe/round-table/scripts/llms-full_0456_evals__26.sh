curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/diff" \
  -G \
  --data-urlencode "from.revision=1" \
  --data-urlencode "to.revision=2" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

