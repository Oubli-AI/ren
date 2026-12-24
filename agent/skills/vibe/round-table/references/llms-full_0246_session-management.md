
## Session management

## Overview

Building an agent frontend requires coordinating several moving parts: fetching authentication tokens, connecting to a room, dispatching an agent, and then interacting with it through media, data, and state APIs. The `Session` API handles this orchestration for you, giving you a single entry point that manages the full lifecycle of a 1:1 agent interaction.

Without `Session`, you need to generate tokens manually, call `Room.connect`, set up agent dispatch configuration, and manage cleanup yourself. `Session` wraps all of this into a simple start/end interface while still giving you access to lower-level APIs when needed.

`Session` is available on Web, Swift, Kotlin, Flutter, Rust, and React Native.

> ℹ️ **Note**
> 
> If you're using a platform that doesn't yet support Session APIs, you can use manual token generation and connect directly with `Room.connect`. See [Token creation](https://docs.livekit.io/frontends/reference/tokens-grants.md) for details.

## Session lifecycle

A session has four stages:

1. **Create**: Initialize a session with a `TokenSource` and options including the agent name. You can target a specific [agent deployment](https://docs.livekit.io/agents/server/agent-dispatch.md#deployments) with the `deployment` option. Otherwise, leave it empty to target production. `TokenSource` handles token fetching, caching, and refreshing — see the [Authentication](https://docs.livekit.io/frontends/build/authentication.md) guide for setup.
2. **Start**: Call `session.start()` to fetch a token, connect to a room, and dispatch the agent.
3. **Interact**: The agent joins the room and begins the conversation. Your frontend can access agent state, media tracks, transcriptions, and data through the session.
4. **End**: Call `session.end()` to disconnect from the room and clean up resources.

## What you get inside a session

Once a session is started and the agent has joined, your frontend has access to the full set of realtime APIs for interacting with the agent.

### Agent state

The agent moves through a lifecycle of states — connecting, listening, thinking, speaking — that your frontend can observe. Use these states to drive UI updates, like showing a visual indicator when the agent is thinking or disabling the microphone when the agent is speaking. State getters like `canListen` and `isFinished` simplify common UI decisions. See [Agent state](https://docs.livekit.io/frontends/build/agent-state.md) for details.

### Media tracks

Your frontend and agent exchange audio and video over media tracks. A simple voice agent subscribes to the user's microphone and publishes its own audio. Agents with vision capabilities can subscribe to the user's camera or screen share. See [Realtime media and data](https://docs.livekit.io/frontends/build/media-data.md) for details.

### Session messages

The session exposes a unified list of messages you can use to build chat panels and message lists. Your SDK provides a Session Messages API that gives you the list and a way to send new chat messages.

The following examples show how to render the message list and send user messages on each platform.

**React**:

```tsx
'use client';

import { useState } from 'react';
import { useAgent, useSessionMessages } from '@livekit/components-react';
import { AgentChatTranscript } from '@/components/agents-ui/agent-chat-transcript';

function ChatInterface({ session }) {
  const { state } = useAgent(session);
  const { messages, send, isSending } = useSessionMessages(session);
  const [chatMessage, setChatMessage] = useState('');

  return (
    <>
      <AgentChatTranscript agentState={state} messages={messages} />
      <div>
        <input
          type="text"
          value={chatMessage}
          onChange={(e) => setChatMessage(e.target.value)}
        />
        <button
          disabled={isSending}
          onClick={() => {
            send(chatMessage);
            setChatMessage('');
          }}
        >
          {isSending ? 'Sending' : 'Send'}
        </button>
      </div>
    </>
  );
}

```

---

**Swift**:

```swift
// In a SwiftUI view with access to your session:
ForEach(session.messages) { message in
  switch message.content {
  case let .agentTranscript(text),
       let .userTranscript(text),
       let .userInput(text):
    Text(text)
  }
}

TextField("Message", text: $inputText)
Button("Send") {
  Task {
    await session.send(text: inputText)
    inputText = ""
  }
}

```

---

**Android**:

```kotlin
val sessionMessages = rememberSessionMessages()

LazyColumn {
  items(items = sessionMessages.messages) { message ->
    Text(message.message)
  }
}

val messageState = rememberTextFieldState()
TextField(state = messageState)
Button(onClick = {
  coroutineScope.launch {
    sessionMessages.send(messageState.text.toString())
    messageState.clearText()
  }
}) {
  Text("Send")
}

```

---

**Flutter**:

```dart
// session.messages is the list; session.sendText() sends user messages
ListView.builder(
  itemCount: session.messages.length,
  itemBuilder: (context, index) {
    final message = session.messages[index];
    return Text(message.content.text);
  },
)

TextField(
  controller: _controller,
  onSubmitted: (text) async {
    await session.sendText(text);
    _controller.clear();
  },
)

```

---

**Rust**:

```rust
use futures::StreamExt;
use livekit_session::SessionEvent;

// session.messages() is the message history,
// session.subscribe() returns the event stream
let mut events = session.subscribe();
tokio::spawn(async move {
    while let Some(event) = events.next().await {
        if let SessionEvent::MessageUpserted(message) = event {
            // Transcripts update as they grow. Print each once it's complete
            if message.is_final {
                println!("{}: {}", message.participant_identity.as_str(), message.text);
            }
        }
    }
});

session.send_text("Hello!").await?;

```

#### Chat messages

Messages that the user or agent types (rather than speaks) appear in the session messages list. Use the Session Messages API's `send()` method to post new messages from the user. The agent can add messages on its side via the same channel.

#### Transcriptions

Transcriptions of agent and user speech are included in the session messages list. They also exist as raw text streams for captions or custom UIs. See [Text streams](https://docs.livekit.io/transport/data/text-streams.md) for details.

### Data and state synchronization

Beyond media and transcriptions, your frontend and agent can exchange arbitrary data. Use byte streams for files and images, RPC for request-response interactions, and state synchronization for shared key-value data that stays in sync across participants. See [Realtime media and data](https://docs.livekit.io/frontends/build/media-data.md#data) for an overview.

## Session lifecycle examples

The following examples show how to create a session, start it (connect and dispatch the agent), and end it on each platform.

**React**:

```tsx
'use client';
import { useEffect } from 'react';
import { useSession, SessionProvider } from '@livekit/components-react';
import { TokenSource } from 'livekit-client';

const tokenSource = TokenSource.sandboxTokenServer('<your development token server id>');

export function App() {
  const session = useSession(tokenSource, { agentName: 'my-agent' });

  useEffect(() => {
    session.start();
    return () => {
      session.end();
    };
  }, []);

  return (
    <SessionProvider session={session}>
      {/* Your app components */}
    </SessionProvider>
  );
}

```

---

**Swift**:

```swift
import LiveKitComponents

let tokenSource = SandboxTokenSource(id: "<your development token server id>")
let session = Session.withAgent("my-agent", tokenSource: tokenSource)

// Start the session
await session.start()

// End the session
await session.end()

```

---

**Android**:

```kotlin
val tokenSource = remember {
    TokenSource.fromSandboxTokenServer("<your development token server id>")
}
val session = rememberSession(tokenSource = tokenSource)

LaunchedEffect(Unit) {
    session.start()
}

// End the session when done
session.end()

```

---

**Flutter**:

```dart
import 'package:livekit_client/livekit_client.dart' as sdk;

final tokenSource = sdk.SandboxTokenSource(sandboxId: "<your development token server id>");
final session = sdk.Session.fromConfigurableTokenSource(
  tokenSource,
  const TokenRequestOptions(agentName: "my-agent"),
);

await session.start();

// End the session when done
await session.end();

```

---

**Rust**:

```rust
use livekit_session::{Session, SessionOptions};
use livekit_token_source::{development_token_server, TokenSourceFetchOptions};

let token_source = development_token_server("<your development token server id>");
let fetch_options = TokenSourceFetchOptions::new().with_agent_name("my-agent");
let session_options = SessionOptions::new_configurable_source(token_source, fetch_options);
let session = Session::new(session_options);

// Start the session
session.start().await?;

// End the session
session.end().await;

```

## Target a deployment

To dispatch your agent from a specific [deployment](https://docs.livekit.io/agents/server/agent-dispatch.md#deployments), set the deployment option when you create the session. Leave it empty to target the production deployment. The option is named `deployment` on Web and React Native, `agentDeployment` on Swift, Android, and Flutter, and `with_deployment` on Rust.

**React**:

```tsx
const session = useSession(tokenSource, {
  agentName: 'my-agent',
  deployment: 'staging',
});

```

---

**Swift**:

```swift
// `withAgent` doesn't take a deployment, so build the session with `tokenOptions`:
let session = Session(
    tokenSource: tokenSource,
    tokenOptions: TokenRequestOptions(agentName: "my-agent", agentDeployment: "staging")
)

```

---

**Android**:

```kotlin
val session = rememberSession(
    tokenSource = tokenSource,
    options = SessionOptions(
        tokenRequestOptions = TokenRequestOptions(
            agentName = "my-agent",
            agentDeployment = "staging",
        ),
    ),
)

```

---

**Flutter**:

```dart
final session = sdk.Session.fromConfigurableTokenSource(
  tokenSource,
  const TokenRequestOptions(agentName: "my-agent", agentDeployment: "staging"),
);

```

---

**React Native**:

```tsx
const session = useSession(tokenSource, {
  agentName: 'my-agent',
  deployment: 'staging',
});

```

---

**Rust**:

```rust
let fetch_options = TokenSourceFetchOptions::new()
    .with_agent_name("my-agent")
    .with_deployment("staging");
let session_options = SessionOptions::new_configurable_source(token_source, fetch_options);
let session = Session::new(session_options);

```

## End-to-end encryption

Use E2EE when content needs to stay fully encrypted from sender to receiver so that no intermediaries (including LiveKit servers) can access or modify it. Sessions can be configured with end-to-end encryption at creation time, where both media tracks and data channels are encrypted with keys distributed by you that the server never sees. See the [Encryption overview](https://docs.livekit.io/transport/encryption.md) for details.

**React**:

```tsx
'use client';
import { useEffect, useState } from 'react';
import { useSession, SessionProvider } from '@livekit/components-react';
import { TokenSource } from 'livekit-client';

const tokenSource = TokenSource.sandboxTokenServer('<your development token server id>');

export function App() {
  const [worker] = useState(() => {
    if (typeof window === 'undefined') {
      return null;
    }
    return new Worker(new URL('livekit-client/e2ee-worker', import.meta.url));
  });

  const session = useSession(tokenSource, {
    agentName: 'my-agent',
    encryption: worker ? { key: 'your-shared-key', worker } : undefined,
  });

  useEffect(() => {
    session.start();
    return () => {
      session.end();
    };
  }, []);

  return (
    <SessionProvider session={session}>
      {/* Your app components */}
    </SessionProvider>
  );
}

```

---

**Swift**:

```swift
import LiveKitComponents

let tokenSource = SandboxTokenSource(id: "<your development token server id>")
let session = Session.withAgent(
    "my-agent",
    tokenSource: tokenSource,
    options: SessionOptions(encryption: .sharedKey("your-shared-key"))
)

await session.start()

```

---

**Android**:

```kotlin
val tokenSource = remember {
    TokenSource.fromSandboxTokenServer("<your development token server id>")
}
val session = rememberSession(
    tokenSource = tokenSource,
    options = SessionOptions(encryption = E2EEOptions(sharedKey = "your-shared-key")),
)

LaunchedEffect(Unit) {
    session.start()
}

```

---

**Flutter**:

```dart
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

```

---

**React Native**:

```tsx
import { useEffect } from 'react';
import { useSession, SessionProvider } from '@livekit/components-react';
import { useRNE2EEManager } from '@livekit/react-native';
import { TokenSource } from 'livekit-client';

const tokenSource = TokenSource.sandboxTokenServer('<your development token server id>');

export function App() {
  const { e2eeManager } = useRNE2EEManager({ sharedKey: 'your-shared-key' });

  const session = useSession(tokenSource, {
    agentName: 'my-agent',
    encryption: { e2eeManager: e2eeManager },
  });

  useEffect(() => {
    session.start();
    return () => {
      session.end();
    };
  }, []);

  return (
    <SessionProvider session={session}>
      {/* Your app components */}
    </SessionProvider>
  );
}

```

---

**Rust**:

```rust
use livekit::e2ee::{
    key_provider::{KeyProvider, KeyProviderOptions},
    E2eeOptions, EncryptionType,
};
use livekit::prelude::RoomOptions;
use livekit_session::{Session, SessionOptions};
use livekit_token_source::{development_token_server, TokenSourceFetchOptions};

let token_source = development_token_server("<your development token server id>");
let fetch_options = TokenSourceFetchOptions::new().with_agent_name("my-agent");

let key_provider =
    KeyProvider::with_shared_key(KeyProviderOptions::default(), b"your-shared-key".to_vec());
let mut room_options = RoomOptions::default();
room_options.encryption = Some(E2eeOptions { encryption_type: EncryptionType::Gcm, key_provider });

let session_options = SessionOptions::new_configurable_source(token_source, fetch_options)
    .with_room_options(room_options);
let session = Session::new(session_options);

session.start().await?;

```

### Toggling encryption at runtime

Call `setEncryptionEnabled` on the session to turn E2EE on or off after the session is started. A common use is downgrading an encrypted session to an unencrypted one when a participant joins without encryption support, so the rest of the room can still communicate with them. Encryption must be configured via the `encryption` option at session creation.

**React**:

```tsx
await session.setEncryptionEnabled(false);

```

---

**Swift**:

```swift
session.setEncryptionEnabled(false)

```

---

**Android**:

```kotlin
session.setEncryptionEnabled(false)

```

---

**Flutter**:

```dart
await session.setEncryptionEnabled(false);

```

---

**React Native**:

```tsx
await session.setEncryptionEnabled(false);

```

---

**Rust**:

```rust
let result = session.set_encryption_enabled(false);

```

> ℹ️ **Custom key providers**
> 
> The `encryption` option on `SessionOptions` covers the shared-key case. For custom key providers, such as per-participant keys or MLS/MEGOLM-style rotation, pass a pre-built `Room` configured with your own key provider. To learn more, see [Using a custom key provider](https://docs.livekit.io/transport/encryption/start.md#custom-key-provider).
> 
> In Rust, set encryption on `RoomOptions` for both cases. For per-participant keys, create a `KeyProvider` with `KeyProvider::new` and call `set_key` for each participant.

## Using AgentSessionProvider

If you're building with [Agents UI](https://docs.livekit.io/frontends/agents-ui.md) components, the `AgentSessionProvider` component wraps the session from `useSession` and provides session context to all child components. Agents UI components like `AgentControlBar`, `AgentChatTranscript`, and the audio visualizers require this provider as an ancestor.

```tsx
'use client';
import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { TokenSource } from 'livekit-client';

const tokenSource = TokenSource.sandboxTokenServer('<your development token server id>');

export function App() {
  const session = useSession(tokenSource, { agentName: 'my-agent' });

  return (
    <AgentSessionProvider session={session}>
      {/* Agents UI components can access session context here */}
    </AgentSessionProvider>
  );
}

```

- **[AgentSessionProvider reference](https://docs.livekit.io/reference/components/agents-ui/component/agent-session-provider.md)**: Full API reference and props documentation.

## Next steps

- **[Authentication](https://docs.livekit.io/frontends/build/authentication.md)**: Configure token generation for development and production.

- **[Agent state](https://docs.livekit.io/frontends/build/agent-state.md)**: Track agent lifecycle states to drive your UI.

- **[Realtime media and data](https://docs.livekit.io/frontends/build/media-data.md)**: Work with audio, video, transcriptions, and data inside a session.

- **[UI components](https://docs.livekit.io/frontends/agents-ui.md)**: Add pre-built components for session management, media, and chat.

---

#### Authentication

---

## Authentication

## Overview

Your frontend app uses a JWT access token to authenticate with LiveKit and specify which agent to dispatch. Generating a token requires API keys so it must be created on a backend server, sent to the frontend, and then provided to the session for connection.  To simplify this process, the session API utilizes a `TokenSource` abstraction that handles the details for you. The SDKs ship with a few different types of `TokenSource` to make it easy to get started and move to production.

### TokenSource

`TokenSource` abstracts away token fetching, caching, and refreshing, and integrates with [Session](https://docs.livekit.io/frontends/build/sessions.md) for automatic room connection and agent dispatch. The following types of `TokenSource` are available:

| Type | Description |
| --- | --- |
| **Token server** | LiveKit Cloud generates tokens for you, which is useful for development and testing but insecure in production. |
| **Endpoint** | Provide a standardized token endpoint on your own backend, with your own authentication headers, and let LiveKit manage the token lifecycle. |
| **Custom** | Provide your own custom asynchronous token generation mechanism. |
| **Literal** | Directly provide tokens that you have generated and fetched yourself. |

For lower-level control, you can generate tokens manually and use `Room.connect` directly. See [Tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md) for more information on token generation.

### Authentication flow

Authentication has three main steps:

1. **Token generation**: Your backend or the LiveKit Cloud token server generates a JWT token that includes agent dispatch information.
2. **Frontend connection**: Your frontend uses the token to connect to a LiveKit room. With `Session`, this happens automatically -- `TokenSource` fetches the token and `Session` handles the connection.
3. **Agent dispatch**: LiveKit reads the agent dispatch information and assigns the specified agent to the room. To target a specific [agent deployment](https://docs.livekit.io/agents/server/agent-dispatch.md#deployments), include a deployment alongside the agent name; leave it empty to target production.

The diagram below shows the different paths you can take for token generation, and how they fit into the flow:

```mermaid
flowchart TD
Start([Frontend App]) --> Choose{Choose token<br/>generation method}

Choose -->|Development| Sandbox[Token Server<br/>LiveKit Cloud]
Choose -->|Production| Endpoint[Your Token Endpoint<br/>Standardized format]
Choose -->|Production| Custom[Custom `TokenSource`<br/>Existing infrastructure]
Choose -->|Manual| Manual[Generate tokens<br/>yourself]

Sandbox --> TokenSourceAPI[`TokenSource`]
Endpoint --> TokenSourceAPI
Custom --> TokenSourceAPI
Manual --> Direct[Room.connect<br/>Direct connection]

TokenSourceAPI --> Token[Get JWT Token<br/>with agent dispatch]
Direct --> Token

Token --> Connect[Connect to<br/>LiveKit Room]
Connect --> Agent[Agent joins<br/>and starts conversation]
```

## Choose a workflow

Pick a token generation approach based on where you are in development.

### Development workflow

Use LiveKit Cloud's token server for quick development and testing. No backend code needed. Your frontend uses a token server `TokenSource`.

- **[Development token server](https://docs.livekit.io/frontends/build/authentication/development-token-server.md)**: Get detailed setup instructions and frontend code examples for all platforms.

### Production workflow

For production, build a standardized token endpoint or use your existing token generation infrastructure with a custom `TokenSource`.

#### Token endpoints

Build your own token endpoint for production use. Your backend generates tokens that include agent dispatch, and your frontend uses an endpoint `TokenSource`.

- **[Token endpoints](https://docs.livekit.io/frontends/build/authentication/endpoint.md)**: Get the endpoint format, implementation guide, and production-ready backend examples.

#### Custom token generation

If you already have a token generation mechanism, use a custom `TokenSource` to integrate it with `Session`. You get token caching and automatic refreshing while using your existing infrastructure.

- **[Custom token generation](https://docs.livekit.io/frontends/build/authentication/custom.md)**: Learn how to integrate your existing token generation with Session APIs.

### Alternative: Manual token generation

If you prefer to generate tokens yourself and use `Room.connect` directly, you skip `Session` entirely and handle room connection and agent lifecycle yourself. You must include agent dispatch information when you create the token.

- **[Tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md)**: Learn about token structure, grants, permissions, and how to create tokens manually.
