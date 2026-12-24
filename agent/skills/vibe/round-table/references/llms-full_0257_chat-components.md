
## Chat components

## Overview

Chat components display the conversation between a user and an agent in realtime. They render two types of content: speech transcriptions (what the agent and user say, converted to text) and text messages (typed input sent through chat). As the conversation progresses, the transcript updates automatically with new messages, and an indicator shows when the agent is processing or composing a response.

> 💡 **Session messages**
> 
> The message list (transcriptions and chat) comes from the session. Read more in the [Session messages](https://docs.livekit.io/frontends/build/sessions.md#session-messages) section.

**AgentChatTranscript** preview:

```tsx
'use client';

import {
  useAgent,
  useSession,
  useSessionContext,
  useSessionMessages,
} from '@livekit/components-react';
import { TokenSource } from 'livekit-client';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentChatTranscript } from '@/components/agents-ui/agent-chat-transcript';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const { state } = useAgent();
  const session = useSessionContext();
  const { messages } = useSessionMessages(session);

  return <AgentChatTranscript agentState={state} messages={messages} />;
}

export default function DemoWrapper() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <Demo />
    </AgentSessionProvider>
  );
}
```

## Components

### AgentChatTranscript

Renders the full conversation history between the user and agent, including both speech transcriptions and text messages. Messages appear in realtime as they're spoken or sent, with the transcript automatically scrolling to show the latest content. Use this as the primary chat interface in your agent frontend.

The component integrates with LiveKit's [text streams](https://docs.livekit.io/transport/data/text-streams.md) to receive transcription data, so it works automatically within an `AgentSessionProvider` context — no manual data fetching or state management required.

- **[AgentChatTranscript reference](https://docs.livekit.io/reference/components/agents-ui/component/agent-chat-transcript.md)**: Full API reference and props documentation.

### AgentChatIndicator

Displays a typing or thinking indicator when the agent is processing input or composing a response. This gives users visual feedback during pauses in the conversation, for example, while the agent is calling an external tool or generating a long response. The indicator responds to the agent's [state](https://docs.livekit.io/frontends/build/agent-state.md), appearing automatically during thinking and speaking phases.

- **[AgentChatIndicator reference](https://docs.livekit.io/reference/components/agents-ui/component/agent-chat-indicator.md)**: Full API reference and props documentation.

## Related

These guides cover the underlying data systems that chat components build on.

- **[Text streams](https://docs.livekit.io/transport/data/text-streams.md)**: Learn about realtime text and transcription streams.

- **[Media controls](https://docs.livekit.io/frontends/agents-ui/media-controls.md)**: Add microphone, camera, and session controls alongside your chat UI.

---

### Reference

---

## LiveKit SDKs

Inlined later as [Overview](https://docs.livekit.io/reference.md).
