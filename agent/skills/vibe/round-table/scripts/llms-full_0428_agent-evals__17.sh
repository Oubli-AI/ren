lk agent eval defaults --json | jq .defaults.definition > defaults.json
# Edit defaults.json
lk agent eval defaults set --file defaults.json

