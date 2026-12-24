import { Room, TokenSource } from 'livekit-client';

// Create the TokenSource. Pass a second argument to send custom headers (e.g. for endpoint auth).
const tokenSource = TokenSource.endpoint("http://localhost:3000/getToken", {
  // TODO: Add your authentication here
  // headers: {
  //   Authorization: `Bearer ${getUserAuthToken()}`,
  // },
});

// Generate a new token
const { serverUrl, participantToken } = await tokenSource.fetch({ roomName: "room name to join" });

// Use the generated token to connect to a room
const room = new Room();
room.connect(serverUrl, participantToken);

