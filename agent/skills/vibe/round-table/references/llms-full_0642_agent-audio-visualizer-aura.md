
## Agent Audio Visualizer – Aura

## Usage

**AgentAudioVisualizerAura** preview:

```tsx
'use client';

    
import { useTheme } from 'next-themes';
import { useSession, useAgent } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentAudioVisualizerAura } from '@/components/agents-ui/agent-audio-visualizer-aura';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const { resolvedTheme: theme } = useTheme();
  const { audioTrack, state } = useAgent();

  return (
    <AgentAudioVisualizerAura
      size="xl"
      color="#1FD5F9"
      colorShift={0.1}
      state={state}
      themeMode={theme}
      audioTrack={audioTrack}
    />
  );
}

export default function DemoWrapper({ session }) {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <Demo />
    </AgentSessionProvider>
  );
}
```

> ℹ️ **Note**
> 
> This component was designed in partnership with Unicorn Studio.

- **[Unicorn Studio](https://www.unicorn.studio/)**: Create jaw-dropping motion and interaction in minutes — no code. Embed with a few clicks.

## Features

- Visualize an agent's audio track
- Customize the color and color shift of the aura
- Select from five sizes: `icon`, `sm`, `md`, `lg`, and `xl`
- Responds to agent state with unique animations
- Light and dark mode support

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-audio-visualizer-aura

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `size?` | enum | `lg` |
| `state?` | enum | `connecting` |
| `color?` | string | – |
| `colorShift?` | number | `0.05` |
| `themeMode?` | enum | – |
| `audioTrack?` | LocalAudioTrack | RemoteAudioTrack | TrackReferenceOrPlaceholder | – |
| `volume?` | number | – |
| `motion?` | AgentMotionPreference | `auto` |
| `fallback?` | ReactNode | – |
| `ref?` | Ref<HTMLDivElement> | – |
| `...props?` | ComponentProps<'div'> | |

---

#### Session management

---

## Agent Session Provider

## Usage

**AgentSessionProvider** preview:

```tsx
'use client';

import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      {/* Agent UI application components go here */}
    </AgentSessionProvider>
  );
}
```

## Features

- Provides the agent session to the descendant components
- Ensures remote participants’ audio tracks (microphones and screen share) are audible

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-session-provider

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `session` | UseSessionReturn | – |
| `children` | ReactNode | – |
| `room?` | Room | – |
| `volume?` | number | – |
| `muted?` | boolean | – |
