import assert from 'node:assert/strict'
import { test } from 'node:test'
import { runRon } from './ron-run.ts'
import type { PromptAttachment } from './prompt-attachments.ts'

function sseResponse(sessionId: string): Response {
  const frames = [
    { version: 1, sequence: 1, session_id: sessionId, run_id: 'r1', node_path: [], type: 'run_started' },
    { version: 1, sequence: 2, session_id: sessionId, run_id: 'r1', node_path: [], type: 'text_delta', data: 'Draft ready.' },
    { version: 1, sequence: 3, session_id: sessionId, run_id: 'r1', node_path: [], type: 'run_finished', status: 'completed' },
  ]
  const body = frames.map((item) => `data: ${JSON.stringify(item)}\n\n`).join('')
  return new Response(body, { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
}

test('runRon serializes prompt_attachments and screen_frame into POST /chat', async () => {
  let postedUrl = ''
  let postedBody: Record<string, unknown> = {}
  const attachment: PromptAttachment = {
    id: 'att-1',
    kind: 'tab',
    title: 'DeepSeek R2 Architecture',
    url: 'https://example.com/deepseek-r2',
    source: 'Example Tech',
    text: 'Full extracted article body.',
  }
  const state = await runRon({
    apiBase: 'http://localhost:8765',
    destination: 'document',
    sessionId: 'ron-doc-test',
    userId: 'user-1',
    message: 'Add an architecture section grounded on this article.',
    promptAttachments: [attachment],
    screenFrame: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=',
    fetcher: async (input, init) => {
      postedUrl = String(input)
      postedBody = JSON.parse(String(init?.body || '{}')) as Record<string, unknown>
      return sseResponse('ron-doc-test')
    },
  })

  assert.equal(postedUrl, 'http://localhost:8765/chat')
  assert.equal(postedBody["destination"], 'document')
  assert.equal(postedBody["session_id"], 'ron-doc-test')
  assert.deepEqual(postedBody["prompt_attachments"], [attachment])
  assert.equal(
    postedBody["screen_frame"],
    'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=',
  )
  assert.equal(state.status, 'completed')
})

test('runRon omits prompt_attachments and screen_frame when empty', async () => {
  let postedBody: Record<string, unknown> = {}
  await runRon({
    apiBase: 'http://localhost:8765',
    destination: 'document',
    sessionId: 'ron-doc-plain',
    userId: 'user-1',
    message: 'Summarize the page.',
    promptAttachments: [],
    fetcher: async (_input, init) => {
      postedBody = JSON.parse(String(init?.body || '{}')) as Record<string, unknown>
      return sseResponse('ron-doc-plain')
    },
  })

  assert.equal('prompt_attachments' in postedBody, false)
  assert.equal('screen_frame' in postedBody, false)
})

const reply = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status })
const turnedAway = () => reply({ detail: 'Session already has a reserved invocation.' }, 409)
const answering = { version: 1, session_id: 'context-1', run_id: 'r1', status: 'running', active: true, sequence: 4, replay_after: 4, messages: [],
  steering: [{ id: 's1', message: 'A text came in.', status: 'queued', agent: 'main' }] }
const busy = { apiBase: 'http://localhost:8765', destination: 'context' as const, sessionId: 'context-1', userId: 'user-1', message: 'A text came in.' }

test('a message for a busy agent is handed to the run under way', async () => {
  const calls: [string, unknown][] = []
  await runRon({ ...busy, whenBusy: 'handOver', fetcher: async (input, init) => {
    calls.push([String(input), init?.body && JSON.parse(String(init.body))])
    return String(input).endsWith('/chat') ? turnedAway() : reply({ id: 's1', status: 'queued' })
  } })
  assert.deepEqual(calls.map(([url]) => url), ['http://localhost:8765/chat', 'http://localhost:8765/sessions/context-1/steer'])
  assert.deepEqual(calls[1]?.[1], { user_id: 'user-1', message: 'A text came in.' })
})

test('a question for a busy agent waits for the run that reads it', async () => {
  const frame = (sequence: number, run_id: string, type: string, rest: object = {}) =>
    `data: ${JSON.stringify({ version: 1, sequence, session_id: 'context-1', run_id, node_path: [], type, ...rest })}\n\n`
  const streams = [
    frame(5, 'r1', 'run_finished', { status: 'completed' }), // finished before it read the question
    frame(6, 'r2', 'run_started') + frame(7, 'r2', 'steering_applied', { id: 's1', agent: 'main', message: 'A text came in.' })
      + frame(8, 'r2', 'text_delta', { data: 'Read it.' }) + frame(9, 'r2', 'run_finished', { status: 'completed' }),
  ]
  const state = await runRon({ ...busy, whenBusy: 'follow', fetcher: async (input) => {
    const url = String(input)
    if (url.endsWith('/chat')) return turnedAway()
    if (url.endsWith('/steer')) return reply({ id: 's1', status: 'queued' })
    return url.includes('/events') ? new Response(streams.shift(), { headers: { 'Content-Type': 'text/event-stream' } }) : reply(answering)
  } })
  assert.equal(state.sequence, 9)
  assert.equal(state.messages.at(-1)?.parts.some((part) => part.kind === 'text' && part.text === 'Read it.'), true)
})

test('a busy agent the message cannot be handed to still says why', async () => {
  await assert.rejects(runRon({ ...busy, whenBusy: 'handOver', fetcher: async () => turnedAway() }), /409/)
  await assert.rejects(runRon({ ...busy, fetcher: async () => turnedAway() }), /reserved invocation/)
})

test('the sender knows whether the server has the message', async () => {
  let accepted = 0
  const sent = { ...busy, whenBusy: 'handOver' as const, onAccepted: () => { accepted += 1 } }
  await assert.rejects(runRon({ ...sent, fetcher: async () => { throw new TypeError('Failed to fetch') } }), /Failed to fetch/)
  await assert.rejects(runRon({ ...sent, fetcher: async () => turnedAway() }), /409/)
  assert.equal(accepted, 0)
  await runRon({ ...sent, fetcher: async () => sseResponse('context-1') })
  await runRon({ ...sent, fetcher: async (input) => String(input).endsWith('/chat') ? turnedAway() : reply({ id: 's1', status: 'queued' }) })
  assert.equal(accepted, 2)
})
