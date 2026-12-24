curl -sS -w "latency: %{time_connect}\\n" -so /dev/null https://api.deepgram.com
# latency: 0.203186
