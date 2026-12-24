curl -X PUT "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/draft" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 40
        }
      ]
    }
  }'

