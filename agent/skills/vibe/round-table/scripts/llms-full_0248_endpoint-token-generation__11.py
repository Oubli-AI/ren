# server.py
import os
import uuid
from typing import Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from google.protobuf import json_format
from livekit import api
from pydantic import BaseModel
import uvicorn

app = FastAPI()

# TODO: Replace with the names of the agents that a client can dispatch.
ALLOWED_AGENTS = ['my-agent']


# The endpoint doesn't read `participant_identity`.
class TokenRequest(BaseModel):
    room_name: Optional[str] = None
    participant_name: Optional[str] = None
    participant_metadata: Optional[str] = None
    participant_attributes: Optional[Dict[str, str]] = None
    room_config: Optional[dict] = None


class User(BaseModel):
    id: str
    name: str


# TODO: Before you deploy, replace this with the authentication for your app.
# Return the user for a valid request, or raise a 401 error.
# This placeholder accepts every request as a new user.
async def authenticate(authorization: str = Header(default='')) -> User:
    return User(id=f'quickstart-{uuid.uuid4()}', name='quickstart-username')


# TODO: Before you deploy, replace this with the rule for which
# rooms a user can join. This placeholder allows every room.
async def can_join_room(user: User, room_name: str) -> bool:
    return True


@app.post('/getToken', status_code=201)
async def get_token(request: TokenRequest, user: User = Depends(authenticate)):
    # Check that the user can join the requested room. Without a room name, create a new room.
    if request.room_name and not await can_join_room(user, request.room_name):
        raise HTTPException(status_code=403, detail='Forbidden')
    room_name = request.room_name or f'room-{uuid.uuid4()}'

    # The identity comes from the authenticated user, not from the request.
    token = (
        api.AccessToken(os.environ['LIVEKIT_API_KEY'], os.environ['LIVEKIT_API_SECRET'])
        .with_identity(user.id)
        .with_grants(api.VideoGrants(room_join=True, room=room_name))
    )

    # The client sets these values. Don't use them for roles or permissions.
    token = token.with_name(request.participant_name or user.name)
    if request.participant_metadata:
        token = token.with_metadata(request.participant_metadata)
    if request.participant_attributes:
        token = token.with_attributes(request.participant_attributes)

    # Validate `room_config`. Copy only the fields that your app allows.
    try:
        room_config = json_format.ParseDict(
            request.room_config or {}, api.RoomConfiguration(), ignore_unknown_fields=True
        )
    except json_format.ParseError:
        raise HTTPException(status_code=400, detail='Invalid room configuration')
    if room_config.agents:
        agent = room_config.agents[0]
        if agent.agent_name not in ALLOWED_AGENTS:
            raise HTTPException(status_code=400, detail='Agent not allowed')
        # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
        if agent.deployment:
            raise HTTPException(status_code=400, detail='Deployment not allowed')
        # The client sets the agent metadata. Handle it as user input in your agent.
        dispatch = api.RoomAgentDispatch(agent_name=agent.agent_name, metadata=agent.metadata)
        token = token.with_room_config(api.RoomConfiguration(agents=[dispatch]))

    return {
        'server_url': os.environ['LIVEKIT_URL'],
        'participant_token': token.to_jwt(),
    }


if __name__ == '__main__':
    uvicorn.run(app, port=3000)

