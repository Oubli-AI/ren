import LiveKitComponents

struct MyEndpointTokenSource: EndpointTokenSource {
    let url: URL
    let headers: [String: String]
}

@main
struct SessionApp: App {
    let session: Session

    init() {
        let tokenSource = MyEndpointTokenSource(
            url: URL(string: "http://localhost:3000/getToken")!,
            headers: ["Authorization": "Bearer \(getUserAuthToken())"]  // your app's auth token
        ).cached()
        session = Session(tokenSource: tokenSource, tokenOptions: TokenRequestOptions())
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(session)
                .alert(session.error?.localizedDescription ?? "Error", isPresented: .constant(session.error != nil)) {
                    Button(action: session.dismissError) { Text("OK") }
                }
                .alert(session.agent.error?.localizedDescription ?? "Error", isPresented: .constant(session.agent.error != nil)) {
                    AsyncButton(action: session.end) { Text("OK") }
                }
        }
    }
}

struct ContentView: View {
    @EnvironmentObject var session: Session

    var body: some View {
        if session.isConnected {
            AsyncButton(action: session.end) {
                Text("Disconnect")
            }
            
            Text(String(describing: session.agent.agentState))
        } else {
            AsyncButton(action: session.start) {
                Text("Connect")
            }
        }
    }
}

