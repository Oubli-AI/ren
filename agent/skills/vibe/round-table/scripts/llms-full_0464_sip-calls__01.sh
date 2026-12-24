curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/calls/${SIP_CALL_ID}/pcap-url" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

