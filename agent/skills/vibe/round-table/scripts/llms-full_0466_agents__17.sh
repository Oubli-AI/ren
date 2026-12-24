curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:startBuild" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tag": "Gs5kPe7WqJ4x",
    "deployment": "staging",
    "attributes": {
      "git_branch": "main",
      "git_commit": "9f8e7d6"
    }
  }'

