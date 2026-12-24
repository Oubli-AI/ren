// Using Session API (recommended)
import 'package:livekit_client/livekit_client.dart' as sdk;

final tokenSource = sdk.LiteralTokenSource(
  serverUrl: wsUrl,
  participantToken: token,
);
final session = sdk.Session.fromConfigurableTokenSource(tokenSource, const TokenRequestOptions());

// Or using Room.connect directly (lower-level)
final room = sdk.Room();
await room.connect(wsUrl, token);

