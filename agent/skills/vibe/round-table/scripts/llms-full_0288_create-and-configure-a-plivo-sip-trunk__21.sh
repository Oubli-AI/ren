curl "https://api.plivo.com/v1/Account/$PLIVO_AUTH_ID/Zentrunk/Trunk/" \
-u "$PLIVO_AUTH_ID:$PLIVO_AUTH_TOKEN" \
-H 'Content-Type: application/json' \
-H 'Accept: application/json' \
-d '{
  "name": "My LiveKit outbound trunk",
  "trunk_direction": "outbound",
  "credential_uuid": "<credential_uuid>",
  "secure": true
}'

