curl --request POST \
     --header "Content-Type: application/json" \
     --header "Authorization: Token DEEPGRAM_API_KEY" \
     --output your_output_file.mp3 \
     --write-out "Time-to-First-Byte: %{time_starttransfer}s Time-to-Last-Byte: %{time_total}s\n" \
     --data '{"text":"To confirm, is your registration number BY. . 3984. . 0297?"}' \
     --url "https://api.deepgram.com/v1/speak?model=aura-2-thalia-en"
