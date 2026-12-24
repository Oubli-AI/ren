export LIVEKIT_SESSION_TOKEN=$(grep -m1 session_token ~/.livekit/cli-config.yaml | awk '{print $2}')

curl "https://api.livekit.cloud/v0/users/me" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

