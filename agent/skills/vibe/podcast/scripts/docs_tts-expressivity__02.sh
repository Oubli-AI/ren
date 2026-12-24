curl "https://api.deepgram.com/v2/speak?model=flux-haley-en&expressivity=2" \
     -H "Authorization: Token YOUR_DEEPGRAM_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"text": "Your appointment is confirmed for 3pm tomorrow."}' \
     --output audio.mp3
