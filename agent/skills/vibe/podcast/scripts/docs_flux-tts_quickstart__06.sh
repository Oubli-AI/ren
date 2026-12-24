# Connect with wscat for testing.
wscat -H "Authorization: Token YOUR_DEEPGRAM_API_KEY" \
  -c "wss://api.deepgram.com/v2/speak?model=flux-haley-en"

# Then send text frames, e.g.
# {"type": "Speak", "text": "Sure, I can help you cancel your subscription."}
# {"type": "Flush"}
