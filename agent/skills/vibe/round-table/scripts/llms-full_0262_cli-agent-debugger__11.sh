lk agent debugger start --json > /dev/null
lk agent debugger say --json "What are your hours?" | jq -r '.reply'
lk agent debugger stop

