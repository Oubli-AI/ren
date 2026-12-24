curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "phoneNumber": "+14155550123",
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ"
  }'

