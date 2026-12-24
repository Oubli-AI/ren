curl "https://api.livekit.cloud/v0/projects?page.pageSize=50&page.cursor=$CURSOR" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

