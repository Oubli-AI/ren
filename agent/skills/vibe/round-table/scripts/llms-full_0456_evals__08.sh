curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Checks that the agent repeats the order number back to the caller before it looks the order up."
  }'

