
## Agent Audio Visualizer – Wave

## Usage

**AgentAudioVisualizerWave** preview:

```tsx
'use client';

import { useSession, useAgent } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentAudioVisualizerWave } from '@/components/agents-ui/agent-audio-visualizer-wave';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const { audioTrack, state } = useAgent();

  return (
    <AgentAudioVisualizerWave
      size="xl"
      color="#1FD5F9"
      blur={0.1}
      lineWidth={2}
      audioTrack={audioTrack}
      state={state}
      colorShift={0.3}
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

## Features

- Visualize an agent's audio track
- Customize the color, line width and smoothing of the wave
- Select from five sizes: `icon`, `sm`, `md`, `lg`, and `xl`
- Responds to agent state with unique animations

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-audio-visualizer-wave

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `size?` | enum | `lg` |
| `state?` | enum | `speaking` |
| `color?` | string | – |
| `colorShift?` | number | `0.05` |
| `lineWidth?` | number | – |
| `blur?` | number | – |
| `audioTrack?` | LocalAudioTrack | RemoteAudioTrack | TrackReferenceOrPlaceholder | – |
| `volume?` | number | – |
| `motion?` | AgentMotionPreference | `auto` |
| `className?` | string | – |
| `fallback?` | ReactNode | – |
| `ref?` | Ref<HTMLDivElement> | – |
| `...props?` | ComponentProps<'div'> | |
