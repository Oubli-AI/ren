curl -L -X PATCH 'https://api.telnyx.com/v2/fqdn_connections/<connection_id>' \
-H 'Content-Type: application/json' \
-H 'Accept: application/json' \
-H "Authorization: Bearer $TELNYX_API_KEY" \
-d '{
  "inbound": {
    "default_routing_method": "sequential",
    "default_primary_fqdn_id": "<global_fqdn_id>",
    "default_secondary_fqdn_id": "<region_fqdn_id>"
  }
}'

