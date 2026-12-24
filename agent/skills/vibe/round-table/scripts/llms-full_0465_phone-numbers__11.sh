curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers:search" \
  -G \
  --data-urlencode "countryCode=US" \
  --data-urlencode "areaCode=415" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

