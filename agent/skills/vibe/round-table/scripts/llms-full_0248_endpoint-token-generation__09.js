// server.js
import express from 'express';
import { randomUUID } from 'node:crypto';
import { AccessToken, RoomAgentDispatch, RoomConfiguration } from 'livekit-server-sdk';

const app = express();
const port = 3000;

app.use(express.json());

// TODO: Replace with the names of the agents that a client can dispatch.
const ALLOWED_AGENTS = ['my-agent'];

// TODO: Before you deploy, replace this with the authentication for your app.
// Return the user for a valid request, or null.
// This placeholder accepts every request as a new user.
async function authenticate(req) {
  return { id: `quickstart-${randomUUID()}`, name: 'quickstart-username' };
}

// TODO: Before you deploy, replace this with the rule for which
// rooms a user can join. This placeholder allows every room.
async function canJoinRoom(user, roomName) {
  return true;
}

app.post('/getToken', async (req, res) => {
  const user = await authenticate(req);
  if (!user) {
    return res.status(401).send({ error: 'Unauthorized' });
  }

  const body = req.body ?? {};

  // Check that the user can join the requested room. Without a room name, create a new room.
  const requestedRoom = typeof body.room_name === 'string' ? body.room_name : '';
  if (requestedRoom && !(await canJoinRoom(user, requestedRoom))) {
    return res.status(403).send({ error: 'Forbidden' });
  }
  const roomName = requestedRoom || `room-${randomUUID()}`;

  const at = new AccessToken(process.env.LIVEKIT_API_KEY, process.env.LIVEKIT_API_SECRET, {
    // The identity comes from the authenticated user, not from the request.
    identity: String(user.id),

    // The client sets these values. Don't use them for roles or permissions.
    name: body.participant_name ?? user.name,
    metadata: body.participant_metadata ?? '',
    attributes: body.participant_attributes ?? {},

    // Token to expire after 10 minutes
    ttl: '10m',
  });
  at.addGrant({ roomJoin: true, room: roomName });

  // Validate `room_config`. Copy only the fields that your app allows.
  const agent = body.room_config?.agents?.[0];
  if (agent) {
    if (!ALLOWED_AGENTS.includes(agent.agent_name)) {
      return res.status(400).send({ error: 'Agent not allowed' });
    }
    // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
    if (agent.deployment) {
      return res.status(400).send({ error: 'Deployment not allowed' });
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

  res.status(201).send({ server_url: process.env.LIVEKIT_URL, participant_token: participantToken });
});

app.listen(port, () => {
  console.log(`Server listening on port ${port}`);
});

