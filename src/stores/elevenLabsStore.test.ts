import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'
import type { ElevenLabsAgent, ElevenLabsSettings } from '../lib/elevenlabs-agents.ts'

const storage = new Map<string, string>()
Object.defineProperty(globalThis, 'window', { configurable: true, value: {
  addEventListener: () => {},
  localStorage: {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => { storage.set(key, value) },
    removeItem: (key: string) => { storage.delete(key) },
  },
} })

const owners: ElevenLabsSettings = {
  llm: 'gpt-6.2-sol', reasoning_effort: 'max', service_tier: 'standard',
  backup_llm_config: { preference: 'override', order: ['gemini-4-neon', 'gemini-4-hydrogen'] }, cascade_timeout_seconds: 15, realtime_model: null,
}
const model = (llm: string) => ({
  llm, is_checkpoint: false, max_context_limit: 272_000, supports_image_input: true, available_reasoning_efforts: ['none', 'low', 'max'],
  available_service_tiers: ['standard', 'fast'],
})
/** Oubli's server: what it keeps, what it was asked, and the refusal it gives a pick. */
let kept: ElevenLabsSettings, asked: string[], refused: string, busy: Promise<unknown>
const answer = (body: unknown, status = 200) => new Response(body === undefined ? null : JSON.stringify(body), { status })
globalThis.fetch = async (input, init) => {
  const { pathname, searchParams } = new URL(String(input))
  asked.push(`${init?.method ?? 'GET'} ${pathname}`)
  if (init?.method === 'PUT') {
    await busy
    if (refused) return answer({ detail: refused }, 502)
    kept = (JSON.parse(String(init.body)) as { settings: ElevenLabsSettings }).settings
    return answer(undefined, 204)
  }
  if (pathname.endsWith('/session')) return answer({ signedUrl: `wss://${searchParams.get('user_id')}/${kept.llm}` })
  return answer({ models: [model('gpt-6.2-sol'), model('gpt-5.5')], realtime: [], default: owners, mine: kept } satisfies ElevenLabsAgent)
}
const { useElevenLabsStore } = await import('./elevenLabsStore.ts')
const store = () => useElevenLabsStore.getState()

beforeEach(() => {
  kept = owners
  asked = []
  refused = ''
  busy = Promise.resolve()
  useElevenLabsStore.setState({ userId: '', agents: {}, errors: {} })
})

test('someone who picked nothing talks to the owner\'s agent, without a link', async () => {
  assert.equal(await store().session('text', 'u1'), null)
  // Once it is known, nothing more is asked.
  assert.equal(await store().session('text', 'u1'), null)
  assert.deepEqual(asked, ['GET /elevenlabs/text'])
})

test('a pick shows at once, and a conversation waits for it and opens on it', async () => {
  await store().load('text', 'u1')
  let free = () => {}
  busy = new Promise<void>((resolve) => { free = resolve })
  void store().save('text', 'u1', { ...owners, llm: 'gpt-5.5', reasoning_effort: 'low' })
  // Two more before the first is through: only the last goes out.
  void store().save('text', 'u1', { ...owners, llm: 'gpt-5.5', reasoning_effort: 'max' })
  void store().save('text', 'u1', { ...owners, llm: 'gpt-5.5', reasoning_effort: 'low', service_tier: 'fast' })
  assert.equal(store().agents.text?.mine.service_tier, 'fast')
  const opening = store().session('text', 'u1')
  free()
  assert.deepEqual(await opening, { signedUrl: 'wss://u1/gpt-5.5' })
  assert.equal(kept.service_tier, 'fast')
  assert.equal(asked.filter((call) => call.startsWith('PUT')).length, 1)
  assert.equal(asked.at(-1), 'GET /elevenlabs/text/session')
  assert.match(storage.get('oubli-elevenlabs-agents') ?? '', /"service_tier":"fast"/)
})

test('a refused pick goes back to what ElevenLabs has, with its reason', async () => {
  await store().load('text', 'u1')
  refused = 'ElevenLabs: Reasoning effort is not supported for this LLM.'
  await store().save('text', 'u1', { ...owners, llm: 'gpt-5.5' })
  assert.deepEqual(store().agents.text?.mine, owners)
  assert.equal(store().errors.text, refused)
  assert.equal(await store().session('text', 'u1'), null)
})

test('a list that was on its way does not undo a newer pick', async () => {
  await store().load('text', 'u1')
  const loading = store().load('text', 'u1')
  await Promise.resolve()
  const saved = store().save('text', 'u1', { ...owners, llm: 'gpt-5.5' })
  await Promise.all([loading, saved])
  assert.equal(store().agents.text?.mine.llm, 'gpt-5.5')
})

test('another person starts from their own picks', async () => {
  await store().load('text', 'u1')
  await store().save('text', 'u1', { ...owners, llm: 'gpt-5.5' })
  kept = owners
  assert.equal(await store().session('text', 'u2'), null)
  assert.equal(store().userId, 'u2')
})
