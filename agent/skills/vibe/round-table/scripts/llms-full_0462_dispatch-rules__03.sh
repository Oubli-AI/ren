curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/dispatch-rules" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "dispatchRule": {
      "name": "Support calls",
      "trunkIds": [
        "PN_PPN_7kWq2mRtXv4N"
      ],
      "rule": {
        "dispatchRuleIndividual": {
          "roomPrefix": "support-"
        }
      },
      "roomConfig": {
        "agents": [
          {
            "agentName": "support-agent"
          }
        ]
      }
    }
  }'

