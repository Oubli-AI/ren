curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/outbound-trunks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "trunk": {
      "name": "Support outbound",
      "address": "sip.example.com",
      "numbers": [
        "+14155550188"
      ],
      "authUsername": "acme-outbound",
      "authPassword": "Rk3wN7pYc2Hs"
    }
  }'

