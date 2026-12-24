curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/draft:publish" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "draftEtag": "3",
    "message": "Give the order number check more points"
  }'

