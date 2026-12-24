lk sip outbound create \
  --name "My outbound trunk" \
  --address sip.telnyx.com \
  --numbers +15105550100 \
  --auth-user "$SIP_AUTH_USERNAME" \
  --auth-pass "$SIP_AUTH_PASSWORD"

