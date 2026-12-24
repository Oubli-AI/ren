curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/participants" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "participant": {
      "sipTrunkId": "ST_Lb6sQv2JhYfE",
      "sipCallTo": "+14155550142",
      "roomName": "support-4821",
      "participantIdentity": "caller-4821",
      "participantName": "Alex Rivera",
      "waitUntilAnswered": true
    }
  }'

