curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/dispatch-rules/${DISPATCH_RULE_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "update": {
      "trunkIds": {
        "add": [
          "ST_Wd9pXk4RmNcT"
        ]
      }
    }
  }'

