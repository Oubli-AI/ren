
## Agent Popup - 01

## Usage

**AgentPopup_01** preview:

```tsx
'use client';

import { TokenSource } from 'livekit-client';
import { AgentPopup_01 } from '@/components/agents-ui/blocks/agent-popup-01/components/agent-popup-block';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  return (
    <AgentPopup_01
      agentName="homepage_agent_v3"
      tokenSource={TOKEN_SOURCE}
      isPreConnectBufferEnabled={true}
      preConnectMessage="Agent is listening, ask it a question"
      audioVisualizer={{"type":"bar","barCount":3}}
      controls={{"leave":false,"microphone":true,"chat":true,"camera":true,"screenShare":true}}
    />
  );
}
```

## Features

- Show a floating chat-bubble trigger that expands into a compact agent session popup.
- Connect the agent session when the popup opens and disconnect it when the popup closes.
- Toggle chat, camera, and screen share support in the control bar.
- Show a pre-connect shimmer prompt before the first message arrives.
- Configure a custom logo, agent name, and brand color for the trigger bubble.

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-popup-01

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `logo?` | string | – |
| `agentName?` | string | `Agent` |
| `tokenSource` | TokenSourceConfigurable | TokenSourceFixed | – |
| `themeMode?` | enum | – |
| `preConnectMessage?` | string | `'Agent is listening, ask it a question'` |
| `controls?` | AgentControlBarControls | `{
  leave: false,
  microphone: true,
  chat: false,
  camera: false,
  screenShare: false,
}` |
| `triggerColor?` | `#${string}` | – |
| `isPreConnectBufferEnabled?` | boolean | `true` |
| `audioVisualizer?` | AudioVisualizerConfig | `{
    type: 'bar',
    size: 'lg',
  }` |

---

### Components

#### Media controls

---

## Agent Control Bar

## Usage

**AgentControlBar** preview:

```tsx
'use client';

import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentControlBar } from '@/components/agents-ui/agent-control-bar';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <AgentControlBar
        variant="livekit"
        isChatOpen={false}
        isConnected={true}
        controls={{"leave":true,"microphone":true,"screenShare":true,"camera":true,"chat":true}}
      />
    </AgentSessionProvider>
  );
}
```

## Features

- Configure which controls are visible: `microphone`, `camera`, `screenShare`, `chat`, and `leave`
- Select from three styles: `default`, `outline`, and `livekit`
- Control chat input visibility with `isChatOpen` and `onIsChatOpenChange`
- Persist user device preferences with `saveUserChoices` (enabled by default)
- Handle device errors

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-control-bar

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `variant?` | enum | `default` |
| `controls?` | AgentControlBarControls | `{
  leave: true,
  microphone: true,
  screenShare: true,
  camera: true,
  chat: true,
}` |
| `saveUserChoices?` | boolean | `true` |
| `isConnected?` | boolean | – |
| `isChatOpen?` | boolean | – |
| `onDisconnect?` | () => void | – |
| `onIsChatOpenChange?` | (open: boolean) => void | – |
| `onDeviceError?` | (error: { source: Source; error: Error; }) => void | – |
| `ref?` | Ref<HTMLDivElement> | – |
| `...props?` | ComponentProps<'div'> | |
