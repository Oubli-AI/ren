import { test } from 'node:test'
import assert from 'node:assert/strict'
import { parseQuickAgentRequest } from './quick-agent.ts'

const request = {
  text: 'Plan my week',
  attachments: [{ id: 'tab-1', kind: 'tab', title: 'Calendar', text: 'Mon: gym', url: 'https://calendar.example' }],
  agent: { kind: 'project', id: 'p1', name: 'Events (EV)', description: 'Discuss the project.' },
  selection: { model: 'agent', provider: 'elevenlabs', effort: '' },
}

test('reads back what the prompt window sent', () => {
  assert.deepEqual(parseQuickAgentRequest(JSON.parse(JSON.stringify(request))), {
    ...request,
    attachments: [{ ...request.attachments[0], source: undefined }],
    agent: { ...request.agent, model: undefined },
  })
})

test('refuses anything that is not a whole request', () => {
  assert.equal(parseQuickAgentRequest(null), null)
  assert.equal(parseQuickAgentRequest({ ...request, agent: { ...request.agent, kind: 'robot' } }), null)
  assert.equal(parseQuickAgentRequest({ ...request, attachments: [{ id: 'x', kind: 'nope', title: '', text: '' }] }), null)
  assert.equal(parseQuickAgentRequest({ ...request, selection: { model: 'm' } }), null)
})
