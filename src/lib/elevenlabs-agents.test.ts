import assert from 'node:assert/strict'
import { test } from 'node:test'
import { approvalResult, sessionVariables } from './elevenlabs-agents.ts'

test('a session carries the user and every perm_* as asks-first', () => {
  assert.deepEqual(sessionVariables('u1'), {
    user_id: 'u1', perm_use_apps: 'prompt', perm_send_messages: 'prompt', perm_read_messages: 'prompt', perm_purchases: 'prompt',
    perm_install_apps: 'prompt', perm_cloud_coding: 'prompt', perm_deploy: 'prompt', perm_create_music: 'prompt',
  })
})

test('request_approval answers as the phone does', () => {
  assert.deepEqual(JSON.parse(approvalResult(true)), { approved: true, remember_decision: false })
})
