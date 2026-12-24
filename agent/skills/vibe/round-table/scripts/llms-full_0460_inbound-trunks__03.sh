curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/inbound-trunks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "trunk": {
      "name": "Support inbound",
      "numbers": [
        "+14155550188"
      ],
      "authUsername": "acme-support",
      "authPassword": "v8Qm2xLr5TzW",
      "ringingTimeout": "30s",
      "maxCallDuration": "3600s",
      "krispEnabled": true
    }
  }'

