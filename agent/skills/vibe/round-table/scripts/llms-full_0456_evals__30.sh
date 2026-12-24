curl -X PUT "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/eval-defaults" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "definition": {
      "judge": {
        "panel": {
          "decide": "unanimous"
        }
      }
    }
  }'

