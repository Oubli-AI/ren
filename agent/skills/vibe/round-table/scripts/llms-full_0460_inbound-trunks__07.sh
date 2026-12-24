curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/inbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "update": {
      "numbers": {
        "add": [
          "+14155550199"
        ]
      }
    }
  }'

