
## Start Audio Button

## Usage

**StartAudioButton** preview:

```tsx
'use client';

import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { StartAudioButton } from '@/components/agents-ui/start-audio-button';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <StartAudioButton label="Start Audio"/>
    </AgentSessionProvider>
  );
}
```

## Features

- Displays a button for starting the agent session's audio tracks when the browser blocks audio playback

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/start-audio-button

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `size?` | enum | `default` |
| `variant?` | enum | `default` |
| `room?` | Room | – |
| `label` | string | – |
| `ref?` | Ref<HTMLButtonElement> | – |
| `...props?` | ComponentProps<'button'> | |

---

#### Chat components

---

## Agent Chat Indicator

## Usage

**AgentChatIndicator** preview:

```tsx
import { AgentChatIndicator } from '@/components/agents-ui/agent-chat-indicator';

export function Demo() {
  return (
    <AgentChatIndicator
      size={undefined}
    />
  );
}
```

## Features

- Display a pulsing chat indicator
- Select from three sizes: `sm`, `md`, and `lg`
- Communicate asynchronous agent states to the user

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-chat-indicator

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `size?` | enum | `md` |
| `className?` | string | – |
| `ref?` | Ref<HTMLSpanElement> | – |
| `...props?` | ComponentProps<'span'> | |
