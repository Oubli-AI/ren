
## Agent Track Toggle

## Usage

**AgentTrackToggle** preview:

```tsx
'use client';

import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentTrackToggle } from '@/components/agents-ui/agent-track-toggle';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');
  
export function Demo() {
  const session = useSession(TOKEN_SOURCE);
  const handlePressedChange = (pressed: boolean) => console.log('pressed', pressed);

  return (
    <AgentSessionProvider session={session}>
      <AgentTrackToggle
        variant="default"
        source="microphone"
        pressed={false}
        pending={false}
        disabled={false}
        onPressedChange={handlePressedChange}
      />
    </AgentSessionProvider>
  );
}
```

## Features

- Toggle the capture of a client's media input (microphone, camera, screen share)
- Select from five sizes: `icon`, `sm`, `md`, `lg`, and `xl`
- Select from three styles: `default`, `outline`, and `livekit`

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-track-toggle

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `size?` | enum | `default` |
| `variant?` | enum | `default` |
| `ref?` | Ref<HTMLButtonElement> | – |
| `source` | enum | – |
| `pending?` | boolean | – |
| `pressed?` | boolean | – |
| `defaultPressed?` | boolean | – |
| `onPressedChange?` | (pressed: boolean) => void | – |
| `...props?` | ComponentProps<'button'> | |

---

#### Audio visualizers

---

## Agent Audio Visualizer – Bar

## Usage

**AgentAudioVisualizerBar** preview:

```tsx
'use client';

import { useSession, useAgent } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentAudioVisualizerBar } from '@/components/agents-ui/agent-audio-visualizer-bar';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const { audioTrack, state } = useAgent();

  return (
    <AgentAudioVisualizerBar
      size="lg"
      color={undefined}
      barCount={5}
      state={state}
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

## Features

- Visualize an agent's audio track
- Configure the number of bars used in the visualizer
- Select from five sizes: `icon`, `sm`, `md`, `lg`, and `xl`
- Responds to agent state with unique animations

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-audio-visualizer-bar

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `size?` | enum | `md` |
| `state?` | enum | `connecting` |
| `color?` | string | – |
| `barCount?` | number | – |
| `audioTrack?` | LocalAudioTrack | RemoteAudioTrack | TrackReferenceOrPlaceholder | – |
| `volumeBands?` | number[] | – |
| `motion?` | AgentMotionPreference | `auto` |
| `className?` | string | – |
| `children?` | ReactNode | – |
| `ref?` | Ref<HTMLDivElement> | – |
| `...props?` | ComponentProps<'div'> | |
