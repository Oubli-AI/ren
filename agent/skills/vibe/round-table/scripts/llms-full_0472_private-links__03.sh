curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/private-links" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "customer-redis",
    "region": "us-east",
    "port": 6379,
    "endpoint": "com.amazonaws.vpce.us-east-1.vpce-svc-0a1b2c3d4e5f67890"
  }'

