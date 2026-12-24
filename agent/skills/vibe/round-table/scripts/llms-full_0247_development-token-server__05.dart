import 'package:livekit_client/livekit_client.dart' as sdk;

final tokenSource = sdk.DevelopmentTokenSource(id: "<your development token server id>");
final session = sdk.Session.withAgent("my-agent", tokenSource: tokenSource);

/* ... */

await session.start();

// Use session to further build out your application.

