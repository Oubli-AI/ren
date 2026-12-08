import assert from 'node:assert/strict'
import { test } from 'node:test'
import { approvalResult, chosenMatrix, followVoice, frequencyLevels, sessionVariables } from './elevenlabs-agents.ts'

test('a session carries the user and every perm_* as asks-first', () => {
  assert.deepEqual(sessionVariables('u1'), {
    user_id: 'u1', perm_use_apps: 'prompt', perm_send_messages: 'prompt', perm_read_messages: 'prompt', perm_purchases: 'prompt',
    perm_install_apps: 'prompt', perm_cloud_coding: 'prompt', perm_deploy: 'prompt', perm_create_music: 'prompt',
  })
})

test('request_approval answers as the phone does', () => {
  assert.deepEqual(JSON.parse(approvalResult(true)), { approved: true, remember_decision: false })
})

test('the Matrix follows the voice', () => {
  const levels = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
  assert.deepEqual(followVoice({ connecting: true, tools: 1, speaking: true, levels }), { preset: 'loader' })
  assert.deepEqual(followVoice({ connecting: false, tools: 1, speaking: true, levels }), { preset: 'snake' })
  assert.deepEqual(followVoice({ connecting: false, tools: 0, speaking: true, levels }), { preset: 'vu', levels })
  assert.deepEqual(followVoice({ connecting: false, tools: 0, speaking: false, levels }), { preset: 'pulse' })
})

test('frequency bytes become seven bands of 0 to 1', () => {
  const bytes = Uint8Array.from({ length: 14 }, (_, index) => index < 2 ? 255 : 0)
  assert.deepEqual(frequencyLevels(bytes), [1, 0, 0, 0, 0, 0, 0])
  assert.deepEqual(frequencyLevels(new Uint8Array(3)), [0, 0, 0, 0, 0, 0, 0])
})

test('matrix_show takes the Matrix presets and voice gives it back', () => {
  assert.deepEqual(chosenMatrix({ preset: 'voice' }), { show: null })
  assert.deepEqual(chosenMatrix({ preset: 'digit', digit: 7, fps: 0 }),
    { show: { preset: 'digit', digit: 7, pattern: undefined, brightness: undefined, fps: undefined, loop: undefined } })
  assert.deepEqual(chosenMatrix({ preset: 'pattern', pattern: [[0, 2], [-1, 0.5]] }),
    { show: { preset: 'pattern', digit: undefined, pattern: [[0, 1], [0, 0.5]], brightness: undefined, fps: undefined, loop: undefined } })
  assert.ok('error' in chosenMatrix({ preset: 'vu' }))
  assert.ok('error' in chosenMatrix({ preset: 'digit' }))
  assert.ok('error' in chosenMatrix({ preset: 'pattern' }))
})
