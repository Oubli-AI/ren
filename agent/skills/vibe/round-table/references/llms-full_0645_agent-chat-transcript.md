
## Agent Chat Transcript

## Usage

**AgentChatTranscript** preview:

```tsx
'use client';

import { 
  useSession, 
  useAgent,
  useSessionContext,
  useSessionMessages, 
} from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentChatTranscript } from '@/components/agents-ui/agent-chat-transcript';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const { state } = useAgent();
  const session = useSessionContext();
  const { messages } = useSessionMessages(session);

  return (
    <AgentChatTranscript
      agentState={state}
      messages={messages}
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

- Display the session's chat history in a styled list
- Renders the [`AgentChatIndicator`](https://docs.livekit.io/reference/components/agents-ui/component/agent-chat-indicator.md) when the `agentState` is "thinking"
- Supports both plain text and markdown formatting
- Automatically scrolls to the latest message
- Handles message updates and deletions

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/agent-chat-transcript

```

## Props

| Prop name | Type | Default |
| --------- | ---- | ------- |
| `autoScroll?` | boolean | `true` |
| `scrollAnchor?` | boolean | "user" | "other" | "any" | – |
| `scrollButtonRender?` | any | – |
| `scrollButtonBehavior?` | any | – |
| `scrollButtonDirection?` | any | – |
| `agentState?` | enum | – |
| `messages?` | ReceivedMessage[] | `[]` |
| `labels?` | Partial<AgentChatTranscriptLabels> | – |
| `className?` | string | – |
| `ref?` | Ref<HTMLDivElement> | – |
| `...props?` | ComponentProps<'div'> , ComponentProps<typeof MessageScrollerProvider>, ComponentProps<typeof MessageScrollerViewport>, ComponentProps<typeof MessageScrollerContent> | |

---

#### Miscellaneous

---

## Next.js API Token Route

## Usage

1. Add your LiveKit API keys to a `.env.local` file in your project root.

   ```env
   LIVEKIT_API_KEY=your-api-key
   LIVEKIT_API_SECRET=your-api-secret
   LIVEKIT_URL=your-livekit-url

   ```
2. Create a new  [TokenSource](https://docs.livekit.io/frontends/build/authentication/endpoint.md) that points your new `/api/token` endpoint.

   ```tsx
   'use client';

   import { useSession } from '@livekit/components-react';
   import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
   import MyAgent from '@/components/my-agent';

   const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

   export function Demo() {
     const session = useSession(TOKEN_SOURCE);

     return (
       <AgentSessionProvider session={session}>
         <MyAgent />
       </AgentSessionProvider>
     );
   }

   ```

## Features

- Generates a LiveKit session token using a NextJS API route
- Keeps your API keys private

> 🔥 **This route requires authentication in production**
> 
> This route is insecure by default to enable local development. Before you use it in production, add authentication and [authorize each request](https://docs.livekit.io/frontends/build/authentication/endpoint.md#authorize-requests).

## Installation

```bash
pnpm dlx shadcn@latest add @agents-ui/nextjs-api-token-route

```
