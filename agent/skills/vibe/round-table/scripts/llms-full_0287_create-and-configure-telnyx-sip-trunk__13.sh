curl -L 'https://api.telnyx.com/v2/fqdns' \
-H 'Content-Type: application/json' \
-H 'Accept: application/json' \
-H "Authorization: Bearer $TELNYX_API_KEY" \
-d '{
  "connection_id": "<connection_id>",
  "fqdn": "<your SIP subdomain>.us.sip.livekit.cloud",
  "port": 5060,
  "dns_record_type": "a"
}'

