
## React voice AI quickstart

## Overview

This guide walks you through building a voice AI frontend using React and the LiveKit React components library. In less than 10 minutes, you'll have a working frontend that connects to your agent and allows users to have voice conversations through their browser.

## Starter projects

The simplest way to get your first agent running is with the following starter projects. Click "Use this template" in the top right to create a new repo on GitHub, then follow the instructions in the project's README.

- **[Next.js Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/react.md)**: Ready-to-go React starter project. Clone a repo with all the code you need to get started.

- **[Web Embed Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/web-embed.md)**: Ready-to-go web embed starter project. Clone a repo with all the code you need to get started.

## Requirements

The following sections describe the minimum requirements to build a React frontend for your voice AI agent.

### LiveKit Cloud account

This guide assumes you have signed up for a free [LiveKit Cloud](https://cloud.livekit.io/) account. Create a free project to get started with your voice AI application.

### Agent backend

You need a LiveKit agent running on the backend that is configured for your LiveKit Cloud project. Follow the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md) to create and deploy your agent.

### Token server

This guide uses the LiveKit Cloud token server for ease of use. Enable it from your project's [Settings](https://cloud.livekit.io/projects/p_/settings/project) page by toggling **Token server** on, then copy the sandbox ID.

For production usage, you should set up a dedicated token server implementation. See the [authentication](https://docs.livekit.io/frontends/build/authentication.md) guide for more details.

## Setup

Use the instructions in the following sections to set up your new React frontend project.

### Create React project

Create a new React project using your preferred method:

**pnpm**:

```shell
pnpm create vite@latest my-agent-app --template react-ts
cd my-agent-app

```

---

**npm**:

```shell
npm create vite@latest my-agent-app -- --template react-ts
cd my-agent-app

```

### Install packages

Install the LiveKit SDK and React components:

**pnpm**:

```shell
pnpm add @livekit/components-react @livekit/components-styles livekit-client

```

---

**npm**:

```shell
npm install @livekit/components-react @livekit/components-styles livekit-client --save

```

### Add agent frontend code

Replace the contents of your `src/App.tsx` file with the following code:

> ℹ️ **Note**
> 
> Use your own token server ID from your project's [Settings](https://cloud.livekit.io/projects/p_/settings/project) page, and set `agentName` to match your deployed agent's name.

** Filename: `src/App.tsx`**

```tsx
'use client';
import { useEffect } from 'react';
import {
  ControlBar,
  RoomAudioRenderer,
  useSession,
  SessionProvider,
  useAgent,
  BarVisualizer,
} from '@livekit/components-react';
import { TokenSource } from 'livekit-client';
import '@livekit/components-styles';

const tokenSource = TokenSource.developmentTokenServer('<your development token server id>');

export default function App() {
  const session = useSession(tokenSource, { agentName: 'my-agent' });

  // Connect to session
  useEffect(() => {
    session.start();
    return () => {
      session.end();
    };
  }, []);

  return (
    <SessionProvider session={session}>
      <div data-lk-theme="default" style={{ height: '100vh' }}>
        {/* Your custom component with basic video agent functionality. */}
        <MyAgentView />
        {/* Controls for the user to start/stop audio and disconnect from the session */}
        <ControlBar controls={{ microphone: true, camera: false, screenShare: false }} />
        {/* The RoomAudioRenderer takes care of room-wide audio for you. */}
        <RoomAudioRenderer />
      </div>
    </SessionProvider>
  );
}

function MyAgentView() {
  const agent = useAgent();
  return (
    <div style={{ height: '350px' }}>
      <p>Agent state: {agent.state}</p>
      {/* Renders a visualizer for the agent's audio track */}
      {agent.canListen && (
        <BarVisualizer track={agent.microphoneTrack} state={agent.state} barCount={5} />
      )}
    </div>
  );
}

```

## Run your application

Start the development server:

**pnpm**:

```shell
pnpm dev

```

---

**npm**:

```shell
npm run dev

```

Open your browser to the URL shown in the terminal (typically `http://localhost:5173`). You should see your agent frontend with controls to enable your microphone and speak with your agent.

## Next steps

The following resources help you build on your React agent frontend.

- **[Authentication](https://docs.livekit.io/frontends/build/authentication.md)**: Set up production token generation for your frontend.

- **[UI components](https://docs.livekit.io/frontends/agents-ui.md)**: Add pre-built components for media controls, visualizers, and chat.

- **[Session management](https://docs.livekit.io/frontends/build/sessions.md)**: Learn how Session APIs manage room connections and agent lifecycle.

---

#### Starter apps

---

## Starter apps

## Overview

Clone a starter app to get up and running quickly on your preferred platform. Each app is open source under the MIT License. The mobile apps require a hosted token server and can use the [development token server](https://docs.livekit.io/frontends/build/authentication/development-token-server.md) for testing purposes.

![undefined](/images/agents/start/frontend/agent-starter-react-screenshot-dark.png)

## Available starter apps

Each starter app has a dedicated guide with installation instructions, screenshots, and links to the source code:

- **[Next.js Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/react.md)**: A web voice AI assistant built with React and Next.js.

- **[SwiftUI Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/swiftui.md)**: A native iOS, macOS, and visionOS voice AI assistant built in SwiftUI.

- **[Android Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/android.md)**: A native Android voice AI assistant app built with Kotlin and Jetpack Compose.

- **[Flutter Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/flutter.md)**: A cross-platform voice AI assistant app built with Flutter.

- **[React Native Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/react-native.md)**: A native voice AI assistant app built with React Native and Expo.

- **[Web Embed Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/web-embed.md)**: A voice AI agent that can be embedded in any web page.

- **[Unity Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/unity.md)**: A cross-platform voice AI assistant app built with Unity.

## Next steps

Once you have a starter app running, explore these resources to customize your frontend:

- **[Building frontends](https://docs.livekit.io/frontends/build.md)**: Learn about sessions, authentication, media, and more.

- **[UI components](https://docs.livekit.io/frontends/agents-ui.md)**: Pre-built components for media controls, visualizers, and chat.
