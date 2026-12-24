
## Agent Disconnect Button

## Usage

**AgentDisconnectButton** preview:

```tsx
'use client';

import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentDisconnectButton } from '@/components/agents-ui/agent-disconnect-button';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export default function Demo({ session }) {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <AgentDisconnectButton
        size="default"
        variant="destructive"
        disabled={false}
      >
        End Call
      </AgentDisconnectButton>
    </AgentSessionProvider>
  );
}
```

## Features

- Customizable with `icon` and `children` props
- Calls `session.end()` when clicked

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-disconnect-button

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `icon?` | ReactNode | – |
| `size?` | enum | `default` |
| `variant?` | enum | `destructive` |
| `children?` | ReactNode | – |
| `onClick?` | (event: MouseEvent<HTMLButtonElement, MouseEvent>) => void | – |
| `ref?` | Ref<HTMLButtonElement> | – |
| `...props?` | ComponentProps<'button'> | |
