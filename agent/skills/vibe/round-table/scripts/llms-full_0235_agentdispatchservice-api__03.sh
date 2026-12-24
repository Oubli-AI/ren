export TOKEN=$(lk token create \
  --api-key "$LIVEKIT_API_KEY" \
  --api-secret "$LIVEKIT_API_SECRET" \
  --room "my-room" \
  --admin | grep "Access token:" | awk '{print $3}')

