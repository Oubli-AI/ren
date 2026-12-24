lk agent builder get AB_MyAgentId --json | jq .config > config.json
lk agent builder update AB_MyAgentId --config-file config.json

