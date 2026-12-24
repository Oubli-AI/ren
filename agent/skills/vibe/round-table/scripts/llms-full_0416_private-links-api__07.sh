curl -X POST https://agents.livekit.cloud/twirp/livekit.CloudAgent/ListPrivateLinks \
	-H "Authorization: Bearer $TOKEN" \
	-H "X-LIVEKIT-CLI-VERSION: $LIVEKIT_CLI_VERSION" \
	-H 'Content-Type: application/json' \
	-d '{}'

