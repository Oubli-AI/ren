<?php
// server.php
// Note: This example assumes the server is accessible on port 3000 to match the client SDK examples.
// If using Apache/Nginx (typically ports 80/8080), configure your web server to proxy requests
// to port 3000, or update the client SDK examples to use your server's port.

require __DIR__ . '/vendor/autoload.php';

use Agence104\LiveKit\AccessToken;
use Agence104\LiveKit\AccessTokenOptions;
use Agence104\LiveKit\RoomAgentDispatch;
use Agence104\LiveKit\RoomConfiguration;
use Agence104\LiveKit\VideoGrant;

// TODO: Replace with the names of the agents that a client can dispatch.
const ALLOWED_AGENTS = ['my-agent'];

// TODO: Before you deploy, replace this with the authentication for your app.
// Return the user for a valid request, or null.
// This placeholder accepts every request as a new user.
function authenticate(): ?array {
  return ['id' => 'quickstart-' . randomUuid(), 'name' => 'quickstart-username'];
}

// TODO: Before you deploy, replace this with the rule for which
// rooms a user can join. This placeholder allows every room.
function canJoinRoom(array $user, string $roomName): bool {
  return true;
}

function randomUuid(): string {
  $bytes = random_bytes(16);
  $bytes[6] = chr(ord($bytes[6]) & 0x0f | 0x40);
  $bytes[8] = chr(ord($bytes[8]) & 0x3f | 0x80);
  return vsprintf('%s%s-%s-%s-%s-%s%s%s', str_split(bin2hex($bytes), 4));
}

function respond(int $status, array $data): never {
  http_response_code($status);
  header('Content-Type: application/json');
  echo json_encode($data);
  exit;
}

$user = authenticate();
if (!$user) {
  respond(401, ['error' => 'Unauthorized']);
}

// Get the incoming JSON request body
$body = json_decode(file_get_contents('php://input'), true);

// Validate that we have a JSON object
if (!is_array($body)) {
  respond(400, ['error' => 'Invalid JSON in request body']);
}

// Check that the user can join the requested room. Without a room name, create a new room.
$requestedRoom = is_string($body['room_name'] ?? null) ? $body['room_name'] : '';
if ($requestedRoom !== '' && !canJoinRoom($user, $requestedRoom)) {
  respond(403, ['error' => 'Forbidden']);
}
$roomName = $requestedRoom !== '' ? $requestedRoom : 'room-' . randomUuid();

// Define the token options.
$tokenOptions = (new AccessTokenOptions())
  // The identity comes from the authenticated user, not from the request.
  ->setIdentity((string) $user['id'])
  // The client sets these values. Don't use them for roles or permissions.
  ->setName(is_string($body['participant_name'] ?? null) ? $body['participant_name'] : $user['name'])
  ->setMetadata(is_string($body['participant_metadata'] ?? null) ? $body['participant_metadata'] : null)
  ->setAttributes(is_array($body['participant_attributes'] ?? null) ? $body['participant_attributes'] : null);

// Validate `room_config`. Copy only the fields that your app allows.
$agent = $body['room_config']['agents'][0] ?? null;
if ($agent) {
  if (!in_array($agent['agent_name'] ?? null, ALLOWED_AGENTS, true)) {
    respond(400, ['error' => 'Agent not allowed']);
  }
  // Version 1.3.5 of this SDK can't set a deployment.
  if (!empty($agent['deployment'])) {
    respond(400, ['error' => 'Deployment not allowed']);
  }
  $tokenOptions->setRoomConfig((new RoomConfiguration())->setAgents([
    (new RoomAgentDispatch())
      ->setAgentName($agent['agent_name'])
      // The client sets the agent metadata. Handle it as user input in your agent.
      ->setMetadata(is_scalar($agent['metadata'] ?? null) ? (string) $agent['metadata'] : ''),
  ]));
}

// Define the video grants.
$videoGrant = (new VideoGrant())
  ->setRoomJoin()
  // If this room doesn't exist, it'll be automatically created when
  // the first participant joins
  ->setRoomName($roomName);

$token = (new AccessToken(getenv('LIVEKIT_API_KEY'), getenv('LIVEKIT_API_SECRET')))
  ->init($tokenOptions)
  ->setGrant($videoGrant);

respond(201, [
  'server_url' => getenv('LIVEKIT_URL'),
  'participant_token' => $token->toJwt(),
]);

