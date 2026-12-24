// app/api/token/route.ts
import { randomUUID } from 'node:crypto';
import { NextRequest, NextResponse } from 'next/server';
import { AccessToken, RoomAgentDispatch, RoomConfiguration } from 'livekit-server-sdk';

type User = { id: string; name: string };

// TODO: Replace with the names of the agents that a client can dispatch.
const ALLOWED_AGENTS = ['my-agent'];

// TODO: Replace with the authentication for your app. Return the user for a valid
// request, or null. This placeholder rejects every request.
async function authenticate(request: NextRequest): Promise<User | null> {
  return null;
}

// TODO: Replace with the rule for which rooms a user can join.
// This placeholder denies every room.
async function canJoinRoom(user: User, roomName: string): Promise<boolean> {
  return false;
}

export async function POST(request: NextRequest) {
  try {
    const user = await authenticate(request);
    if (!user) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const apiKey = process.env.LIVEKIT_API_KEY;
    const apiSecret = process.env.LIVEKIT_API_SECRET;
    const serverUrl = process.env.LIVEKIT_URL;

    if (!apiKey || !apiSecret || !serverUrl) {
      return NextResponse.json({ error: 'Server configuration error' }, { status: 500 });
    }

    const body = (await request.json().catch(() => null)) ?? {};

    // Check that the user can join the requested room. Without a room name, create a new room.
    const requestedRoom = typeof body.room_name === 'string' ? body.room_name : '';
    if (requestedRoom && !(await canJoinRoom(user, requestedRoom))) {
      return NextResponse.json({ error: 'Forbidden' }, { status: 403 });
    }
    const roomName = requestedRoom || `room-${randomUUID()}`;

    const at = new AccessToken(apiKey, apiSecret, {
      // The identity comes from the authenticated user, not from the request.
      identity: String(user.id),

      // The client sets these values. Don't use them for roles or permissions.
      name: body.participant_name ?? user.name,
      metadata: body.participant_metadata ?? '',
      attributes: body.participant_attributes ?? {},
      ttl: '10m',
    });

    at.addGrant({
      roomJoin: true,
      room: roomName,
      canPublish: true,
      canSubscribe: true,
    });

    // Validate `room_config`. Copy only the fields that your app allows.
    const agent = body.room_config?.agents?.[0];
    if (agent) {
      if (!ALLOWED_AGENTS.includes(agent.agent_name)) {
        return NextResponse.json({ error: 'Agent not allowed' }, { status: 400 });
      }
      // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
      if (agent.deployment) {
        return NextResponse.json({ error: 'Deployment not allowed' }, { status: 400 });
      }
      at.roomConfig = new RoomConfiguration({
        agents: [
          new RoomAgentDispatch({
            agentName: agent.agent_name,
            // The client sets the agent metadata. Handle it as user input in your agent.
            metadata: String(agent.metadata ?? ''),
          }),
        ],
      });
    }

    const participantToken = await at.toJwt();

    return NextResponse.json(
      {
        server_url: serverUrl,
        participant_token: participantToken,
      },
      { status: 201 }
    );
  } catch (error) {
    console.error('Token generation error:', error);
    return NextResponse.json({ error: 'Failed to generate token' }, { status: 500 });
  }
}

