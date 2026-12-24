import 'package:livekit_client/livekit_client.dart' as sdk;
import 'package:livekit_components/livekit_components.dart' as components;

class MyApp extends StatefulWidget {
  @override
  State<MyApp> createState() => _MyAppState();
}

class _MyAppState extends State<MyApp> {
  final tokenSource = sdk.EndpointTokenSource(
    url: Uri.parse("http://localhost:3000/getToken"),
    headers: {'Authorization': 'Bearer ${getUserAuthToken()}'},
  );
  late final session = sdk.Session.fromConfigurableTokenSource(tokenSource);

  @override
  void dispose() {
    session.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return components.SessionContext(
      session: session,
      child: ListenableBuilder(
        listenable: session,
        builder: (context, _) {
          if (session.error != null) {
            return AlertDialog(
              title: Text('Error'),
              content: Text(session.error!.message),
              actions: [
                TextButton(
                  onPressed: session.dismissError,
                  child: Text('OK'),
                ),
              ],
            );
          }

          if (session.isConnected) {
            return ElevatedButton(
              onPressed: () => session.end(),
              child: Text('Disconnect'),
            );
          } else {
            return ElevatedButton(
              onPressed: () => session.start(),
              child: Text('Connect'),
            );
          }
        },
      ),
    );
  }
}

