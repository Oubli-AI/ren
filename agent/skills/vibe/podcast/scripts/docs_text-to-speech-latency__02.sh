time curl -H "Authorization: token $DEEPGRAM_API_KEY" \
 -o "out.mp3" \
-w "dns_resolution: %{time_namelookup}, tcp_established: %{time_connect}, ssl_handshake_done: %{time_appconnect}, TTFB: %{time_starttransfer}\n" \
-X POST \
-d "Welcome to Deepgram! We offer essential building blocks for voice AI." \
"https://api.deepgram.com/v1/speak?model=aura-2-thalia-en"
