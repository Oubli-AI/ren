import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createVibeClient, dialogueLines, vibeTab } from './vibe-api.ts'

test('dialogue lines match each speaker to a voice by name', () => {
  const voices = [{ id: 'v1', name: 'Rachel' }, { id: 'v2', name: 'Adam' }]
  assert.deepEqual(dialogueLines('Rachel: Hi!\n\nadam: Hello there.', voices), [{ voice: 'v1', text: 'Hi!' }, { voice: 'v2', text: 'Hello there.' }])
  assert.throws(() => dialogueLines('Zed: who?', voices), /No voice named Zed/)
})

test('each kind shows in its studio tab', () => {
  assert.equal(vibeTab({ kind: 'image', mime: 'image/png' }), 'image')
  assert.equal(vibeTab({ kind: 'stems', mime: 'application/zip' }), 'music')
  assert.equal(vibeTab({ kind: 'isolated', mime: 'audio/mpeg' }), 'voice')
})

test('a make sends the user and every field, and a refusal says what the server said', async () => {
  const sent: { url: string; body: unknown }[] = []
  const fetcher = (async (url: string, init?: RequestInit) => {
    sent.push({ url, body: JSON.parse(String(init?.body)) })
    return sent.length === 1 ? new Response('[]', { status: 200 }) : new Response(JSON.stringify({ detail: 'Pick an ElevenLabs model.' }), { status: 400 })
  }) as typeof fetch
  const client = createVibeClient('http://ren/', 'user 1', fetcher)
  await client.make({ kind: 'image', provider: 'gemini', prompt: 'koi', source: 'a1', options: { aspect_ratio: '4:5' } })
  assert.equal(sent[0]!.url, 'http://ren/vibe/make')
  assert.deepEqual(sent[0]!.body, { user_id: 'user 1', title: '', kind: 'image', provider: 'gemini', prompt: 'koi', source: 'a1', options: { aspect_ratio: '4:5' } })
  await assert.rejects(client.make({ kind: 'image', provider: 'elevenlabs', prompt: 'koi' }), /Pick an ElevenLabs model/)
  assert.equal(client.fileUrl('a1'), 'http://ren/vibe/library/a1?user_id=user%201')
})
