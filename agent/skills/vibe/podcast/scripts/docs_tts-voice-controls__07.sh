# Connect with wscat for testing.
wscat -H "Authorization: Token DEEPGRAM_API_KEY" \
  -c "wss://api.deepgram.com/v2/speak?model=flux-haley-en&normalize_volume=false"

# Then send text frames, e.g.
# {"type": "Speak", "text": "Hello, how can I help you today?"}
# {"type": "Flush"}
