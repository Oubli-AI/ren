import assert from 'node:assert/strict'
import test from 'node:test'
import { citations, conversation, fetchEpisode, fetchInvitations, inviteGuest, joinRoom, lastSentence, roundTableOf, transcriptOf } from './squad-rooms.ts'

const evidence = [{ id: 'e1', claim: 'The Moon pulls.', source: 'NOAA', url: 'https://example.com' }]

function answering(body: unknown, status = 200) {
  const calls: Array<{ url: string; init: RequestInit | undefined }> = []
  const fetcher: typeof fetch = async (url, init) => {
    calls.push({ url: String(url), init })
    return new Response(JSON.stringify(body), { status })
  }
  return { calls, options: { baseUrl: 'http://x', fetcher } }
}

test('citations are shown beside the words, never in them', () => {
  assert.deepEqual(citations('It rises twice [e1]. Yes [e1] [note].', evidence), { text: 'It rises twice. Yes [note].', cited: evidence })
  assert.equal(citations('It rises twice [e', evidence).text, 'It rises twice')
  assert.equal(citations('It rises **twice**.', evidence).text, 'It rises twice.')
})

test('a segment is one turn, in its latest words, after what was said before', () => {
  const before = transcriptOf({ said: [{ speaker: 'Mo', text: 'Welcome.', at: 1 }] })
  const heard = [
    { segment: 'b', speaker: 'Dana', person: true, text: 'How', at: 3 },
    { segment: 'a', speaker: 'Ana', person: false, text: 'Costs fall.', at: 2 },
    { segment: 'b', speaker: 'Dana', person: true, text: 'How much?', at: 4 },
    { segment: 'c', speaker: 'Ana', person: false, text: ' ', at: 5 },
  ]
  assert.deepEqual(conversation(before, heard).map((said) => [said.speaker, said.text, said.person]), [
    ['Mo', 'Welcome.', false], ['Ana', 'Costs fall.', false], ['Dana', 'How much?', true]])
})

test('the stage shows who everyone is, and the sentence being said', () => {
  const table = roundTableOf({ topic: 'Tides', moderator: { name: 'Mo', character: 'eleanor' }, experts: [{ name: 'Ana', position: 'Build it.' }] })
  assert.deepEqual([table.moderator.character, table.experts[0]?.character], ['eleanor', undefined])
  assert.equal(lastSentence('It rises twice. The Moon '), 'The Moon')
  assert.equal(lastSentence(''), '')
})

test('the owner joins by id and an invited account by its session', async () => {
  const { calls, options } = answering({ url: 'wss://room', token: 'jwt' })
  assert.deepEqual(await joinRoom('dr-1', 'round_table', { userId: 'tim', name: 'Tim' }, options), { url: 'wss://room', token: 'jwt' })
  await joinRoom('dr-1', 'screening', { accessToken: 'session', name: 'Dana' }, options)
  assert.deepEqual(calls.map((call) => call.url), [
    'http://x/deep-research/runs/dr-1/rooms/round_table?user_id=tim', 'http://x/deep-research/invitations/dr-1/rooms/screening'])
  assert.equal(new Headers(calls[1]?.init?.headers).get('Authorization'), 'Bearer session')
})

test('invitations name the rooms there are, and an episode not made yet is none', async () => {
  const invited = answering({ invitations: [{ session_id: 'dr-1', owner: 'tim', invited_by: 'Tim', title: 'Tides', rooms: ['round_table', 'other'] }] })
  assert.deepEqual(await fetchInvitations('session', invited.options), [{ session_id: 'dr-1', invited_by: 'Tim', title: 'Tides', rooms: ['round_table'] }])
  assert.equal(await fetchEpisode('dr-1', answering({ detail: 'not found' }, 404).options), null)
  assert.deepEqual(await inviteGuest('dr-1', 'tim', 'dana@example.com', 'Tim', answering({ guests: ['dana@example.com'] }).options), ['dana@example.com'])
})
