curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/participants:transfer" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "transfer": {
      "roomName": "support-4821",
      "participantIdentity": "caller-4821",
      "transferTo": "tel:+14155550177"
    }
  }'

