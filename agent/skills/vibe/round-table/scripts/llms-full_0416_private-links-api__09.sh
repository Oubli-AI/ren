curl -X POST https://agents.livekit.cloud/twirp/livekit.CloudAgent/GetPrivateLinkStatus \
	-H "Authorization: Bearer $TOKEN" \
	-H "X-LIVEKIT-CLI-VERSION: $LIVEKIT_CLI_VERSION" \
	-H 'Content-Type: application/json' \
	-d '{ "private_link_id": "CAPL_a1b2c3d4e5f6" }'

