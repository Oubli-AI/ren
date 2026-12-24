curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}:rollback" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "revision": 1,
    "message": "Give both criteria equal points again"
  }'

