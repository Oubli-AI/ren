curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/outbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "update": {
      "address": "sip2.example.com"
    }
  }'

