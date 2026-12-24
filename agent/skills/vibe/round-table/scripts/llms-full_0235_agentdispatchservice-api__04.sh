curl -X POST https://<your LiveKit URL domain>/twirp/livekit.AgentDispatchService/CreateDispatch \
	-H "Authorization: Bearer $TOKEN" \
	-H 'Content-Type: application/json' \
	-d '{ "agent_name": "my-agent", "room": "my-room" }'

