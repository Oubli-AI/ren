curl \
  --request POST \
  --header 'Authorization: Token YOUR_DEEPGRAM_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{"text": "Hello, how can I help you today?"}' \
  --url 'https://api.deepgram.com/v1/speak?model=aura-2-thalia-en&tag=VALUE'\
  --output test_audio.wav
