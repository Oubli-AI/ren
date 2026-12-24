
## VoiceAssistantControlBar

_Content not available for /reference/components/react/component/voiceassistantcontrolbar_

---

## Agents UI Components

### Framework

---

## Overview

Inlined earlier as [Agents UI overview](https://docs.livekit.io/reference/components/agents-ui.md).

---

### Blocks

---

## Agent Session View - 01

## Usage

**AgentSessionView_01** preview:

```tsx
'use client';

import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentSessionView_01 } from '@/components/agents-ui/blocks/agent-session-view-01/components/agent-session-block';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <AgentSessionView_01
        preConnectMessage="Agent is listening, ask it a question"
        isPreConnectBufferEnabled={true}
        controls={{"leave":true,"microphone":true,"chat":true,"camera":true,"screenShare":true}}
        audioVisualizer={{"type":"aura","colorShift":0.3}}
      />
    </AgentSessionProvider>
  );
}
```

## Features

- Render a complete agent session surface with transcript and controls.
- Toggle chat, camera, and screen share support in the control bar.
- Show a pre-connect shimmer prompt before the first message arrives.
- Configure multiple audio visualizer styles and variant-specific options.
- Pass a custom `className` to extend layout styling.

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-session-view-01

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `ref?` | Ref<HTMLElement> | – |
| `className?` | string | – |
| `themeMode?` | enum | – |
| `preConnectMessage?` | string | `Agent is listening, ask it a question` |
| `controls?` | AgentControlBarControls | `{
  leave: true,
  microphone: true,
  chat: false,
  camera: false,
  screenShare: false,
}` |
| `isPreConnectBufferEnabled?` | boolean | `true` |
| `audioVisualizer?` | any | `{ type: 'bar' }` |
| `onDisconnect?` | () => void | – |
