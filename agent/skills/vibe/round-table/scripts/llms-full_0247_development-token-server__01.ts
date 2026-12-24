import { Room, TokenSource } from 'livekit-client';

// Create the TokenSource
const tokenSource = TokenSource.developmentTokenServer("<your development token server id>");

// Fetch a token (cached and automatically refreshed as needed)
// For agent applications, include agentName in the fetch options
const { serverUrl, participantToken } = await tokenSource.fetch({
  roomName: "room name to join",
  agentName: "my-agent", // Optional: for agent dispatch
  // deployment: "staging", // Optional; empty = production
});

// Use the generated token to connect to a room
const room = new Room();
room.connect(serverUrl, participantToken);

