import 'package:livekit_client/livekit_client.dart' as sdk;

final tokenSource = sdk.SandboxTokenSource(sandboxId: "<your development token server id>");
final session = sdk.Session.withAgent(
  "my-agent",
  tokenSource: tokenSource,
  options: sdk.SessionOptions(
    encryption: await sdk.E2EEOptions.sharedKey("your-shared-key"),
  ),
);

await session.start();

