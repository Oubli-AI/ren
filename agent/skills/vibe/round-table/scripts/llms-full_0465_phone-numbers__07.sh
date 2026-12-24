curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers/${PHONE_NUMBER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Main support line"
  }'

