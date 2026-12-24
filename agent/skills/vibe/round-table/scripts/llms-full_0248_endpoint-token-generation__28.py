# views.py or api/views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from google.protobuf import json_format
import json
import os
import uuid
from livekit import api

# TODO: Replace with the names of the agents that a client can dispatch.
ALLOWED_AGENTS = ['my-agent']

# TODO: Replace with the authentication for your app. Return the user for a valid
# request, or None. This placeholder rejects every request.
def authenticate(request):
    return None

# TODO: Replace with the rule for which rooms a user can join.
# This placeholder denies every room.
def can_join_room(user, room_name):
    return False

@csrf_exempt
@require_http_methods(["POST"])
def get_token(request):
    try:
        user = authenticate(request)
        if not user:
            return JsonResponse({'error': 'Unauthorized'}, status=401)

        try:
            body = json.loads(request.body or '{}')
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return JsonResponse({'error': 'Invalid request body'}, status=400)

        # NOTE: The below is fine for a self contained example, but consider making these environment
        # variables django settings instead: https://docs.djangoproject.com/en/6.0/topics/settings/
        api_key = os.getenv('LIVEKIT_API_KEY')
        api_secret = os.getenv('LIVEKIT_API_SECRET')
        server_url = os.getenv('LIVEKIT_URL')

        if not all([api_key, api_secret, server_url]):
            return JsonResponse(
                {'error': 'Server configuration error'},
                status=500
            )

        # Check that the user can join the requested room. Without a room name, create a new room.
        room_name = body.get('room_name')
        if not isinstance(room_name, str):
            room_name = ''
        if room_name and not can_join_room(user, room_name):
            return JsonResponse({'error': 'Forbidden'}, status=403)
        room_name = room_name or f'room-{uuid.uuid4()}'

        # The identity comes from the authenticated user, not from the request.
        token = api.AccessToken(api_key, api_secret) \
            .with_identity(str(user['id'])) \
            .with_grants(api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
            ))

        # The client sets these values. Don't use them for roles or permissions.
        token = token.with_name(body.get('participant_name') or user['name'])
        if body.get('participant_metadata'):
            token = token.with_metadata(body['participant_metadata'])
        if body.get('participant_attributes'):
            token = token.with_attributes(body['participant_attributes'])

        # Validate `room_config`. Copy only the fields that your app allows.
        try:
            room_config = json_format.ParseDict(
                body.get('room_config') or {}, api.RoomConfiguration(), ignore_unknown_fields=True
            )
        except json_format.ParseError:
            return JsonResponse({'error': 'Invalid room configuration'}, status=400)
        if room_config.agents:
            agent = room_config.agents[0]
            if agent.agent_name not in ALLOWED_AGENTS:
                return JsonResponse({'error': 'Agent not allowed'}, status=400)
            # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
            if agent.deployment:
                return JsonResponse({'error': 'Deployment not allowed'}, status=400)
            # The client sets the agent metadata. Handle it as user input in your agent.
            dispatch = api.RoomAgentDispatch(agent_name=agent.agent_name, metadata=agent.metadata)
            token = token.with_room_config(api.RoomConfiguration(agents=[dispatch]))

        participant_token = token.to_jwt()

        return JsonResponse(
            {
                'server_url': server_url,
                'participant_token': participant_token,
            },
            status=201
        )
    except Exception as e:
        print(f'Token generation error: {e}')
        return JsonResponse(
            {'error': 'Failed to generate token'},
            status=500
        )

