curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
      "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
      "metadata": {
        "customer_name": {
          "type": "string",
          "name": "customer_name",
          "default": "there"
        }
      },
      "httpTools": [
        {
          "name": "get_order",
          "description": "Look up an order by its number.",
          "method": "GET",
          "url": "https://api.example.com/orders/:order_id",
          "parameters": [
            {
              "name": "order_id",
              "description": "The order number."
            }
          ],
          "headers": [
            {
              "name": "Authorization",
              "value": "Bearer {{secrets.ORDERS_API_KEY}}"
            }
          ]
        }
      ],
      "endCallTool": {
        "enabled": true,
        "description": "The caller has no more questions.",
        "instructions": "Thank the caller and say goodbye."
      },
      "keyterms": "Acme, Acme Express"
    }
  }'

