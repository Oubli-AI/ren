
## React Native starter app

## Overview

The React Native voice agent starter app is a cross-platform mobile frontend for voice AI agents, built with [React Native](https://reactnative.dev/) and the LiveKit React Native SDK. It runs on both iOS and Android from a single JavaScript codebase.

## Features

- Cross-platform mobile interface with audio visualizer
- Session management with connect and disconnect controls
- Token server support for quick development

## Prerequisites

The app uses native code, so you build it on your computer. It doesn't run in Expo Go. You need:

- [Node.js](https://nodejs.org/) to install dependencies and run the build commands.
- [Xcode](https://docs.expo.dev/get-started/set-up-your-environment/?platform=ios&device=simulated&mode=development-build&buildEnv=local) to build for iOS. Xcode is available only on macOS.
- [Android Studio](https://docs.expo.dev/get-started/set-up-your-environment/?platform=android&device=simulated&mode=development-build&buildEnv=local) to build for Android.

## Get started

Clone the repository:

```shell
git clone https://github.com/livekit-examples/agent-starter-react-native.git
cd agent-starter-react-native

```

Install dependencies:

```shell
npm install

```

Build and run the app:

**iOS**:

```shell
npx expo run:ios

```

---

**Android**:

```shell
npx expo run:android

```

The app connects to the LiveKit homepage agent by default. To connect to your own agent, edit these values in `hooks/useConnection.tsx`:

- `tokenServerId`: The ID of your [development token server](https://docs.livekit.io/frontends/build/authentication/development-token-server.md).
- `agentName`: Your agent's [dispatch name](https://docs.livekit.io/agents/server/agent-dispatch.md). For example, the Python and Node.js agent starters use `my-agent`.

## Source code

- **[React Native Voice Agent](https://github.com/livekit-examples/agent-starter-react-native)**: A native voice AI assistant app built with React Native and Expo.
