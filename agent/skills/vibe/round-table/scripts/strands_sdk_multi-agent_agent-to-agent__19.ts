import { ClientFactory } from '@a2a-js/sdk/client'
import type { Part } from '@a2a-js/sdk'

const client = await new ClientFactory().createFromUrl('http://localhost:9000')

const task = await client.sendMessage({
  message: {
    kind: 'message',
    messageId: crypto.randomUUID(),
    role: 'user',
    parts: [{ kind: 'text', text: 'Create the spring-launch campaign' }],
  },
})

if (task.kind === 'task' && task.status.state === 'input-required') {
  // The task parked in input-required; read the interrupts it is waiting on.
  const pending = (task.status.message?.parts ?? []).flatMap((part) =>
    part.kind === 'data' && 'interrupts' in part.data
      ? (part.data.interrupts as { interruptId: string }[])
      : []
  )

  // Answer each one on the same taskId.
  const answers: Part[] = pending.map((item) => ({
    kind: 'data',
    data: {
      interruptResponse: {
        interruptId: item.interruptId,
        response: { approved: true },
      },
    },
  }))
}
