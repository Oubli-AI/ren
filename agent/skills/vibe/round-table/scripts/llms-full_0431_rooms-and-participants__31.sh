TOKEN=$(lk token create \
  --join --room my-room --identity viewer \
  --grant '{"canPublish": false, "canPublishData": false}' \
  --token-only)

