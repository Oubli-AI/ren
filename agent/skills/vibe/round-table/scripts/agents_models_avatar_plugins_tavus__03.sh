curl --request POST \
  --url https://tavusapi.com/v2/pals \
  -H "Content-Type: application/json" \
  -H "x-api-key: <api-key>" \
  -d '{
    "pal_name": "My PAL",
    "default_face_id": "<face-id>",
    "pipeline_mode": "echo",
    "layers": {
        "transport": {
            "transport_type": "livekit"
        }
    }
}'

