import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  approvalResult, backupsOf, levelsOf, modelInUse, sameSettings, sessionVariables, withBackup, withModel, type ElevenLabsAgent, type ElevenLabsSettings,
} from './elevenlabs-agents.ts'

test('a session carries the user and every perm_* as asks-first', () => {
  assert.deepEqual(sessionVariables('u1'), {
    user_id: 'u1', perm_use_apps: 'prompt', perm_send_messages: 'prompt', perm_read_messages: 'prompt', perm_purchases: 'prompt',
    perm_install_apps: 'prompt', perm_cloud_coding: 'prompt', perm_deploy: 'prompt', perm_create_music: 'prompt',
  })
})

test('request_approval answers as the phone does', () => {
  assert.deepEqual(JSON.parse(approvalResult(true)), { approved: true, remember_decision: false })
})

const owners: ElevenLabsSettings = {
  llm: 'gpt-6.2-sol', reasoning_effort: 'max', service_tier: 'standard',
  backup_llm_config: { preference: 'override', order: ['gemini-4-neon', 'gemini-4-hydrogen'] }, cascade_timeout_seconds: 15, realtime_model: null,
}
const model = (llm: string, levels: string[] | null, tiers = ['standard']) => ({
  llm, is_checkpoint: false, max_context_limit: 1, supports_image_input: true, available_reasoning_efforts: levels, available_service_tiers: tiers,
})
const agent = (mine: Partial<ElevenLabsSettings> = {}, own: Partial<ElevenLabsSettings> = {}): ElevenLabsAgent => ({
  models: [
    model('gpt-6.2-sol', ['none', 'low', 'medium', 'high', 'xhigh', 'max'], ['standard', 'fast']),
    model('gemini-4-argon', ['minimal', 'low', 'medium', 'high'], ['standard', 'fast']), model('claude-haiku-4-5', null),
  ],
  realtime: ['eleven_realtime_v1_max', 'eleven_realtime_v1_mini'], default: { ...owners, ...own }, mine: { ...owners, ...own, ...mine },
})

test('a model never starts without thinking, and offers no such level', () => {
  const models = agent().models
  assert.deepEqual(models.map(levelsOf), [['low', 'medium', 'high', 'xhigh', 'max'], ['low', 'medium', 'high'], []])
  assert.equal(withModel(agent(), 'text', 'gemini-4-argon').reasoning_effort, 'high')
  assert.equal(withModel(agent(), 'voice', 'gemini-4-argon').reasoning_effort, 'low')
  // The level stays where the next model has it; a model without levels is sent none.
  assert.equal(withModel(agent({ reasoning_effort: 'medium' }), 'text', 'gemini-4-argon').reasoning_effort, 'medium')
  assert.equal(withModel(agent(), 'text', 'claude-haiku-4-5').reasoning_effort, null)
})

test('the fast speed stays only where the next model has it', () => {
  assert.equal(withModel(agent({ service_tier: 'fast' }), 'text', 'gemini-4-argon').service_tier, 'fast')
  assert.equal(withModel(agent({ service_tier: 'fast' }), 'text', 'claude-haiku-4-5').service_tier, 'standard')
})

test('the owner\'s model brings back the owner\'s level and speed', () => {
  const away = { ...agent(), mine: withModel(agent({ service_tier: 'fast' }), 'text', 'claude-haiku-4-5') }
  assert.ok(sameSettings(withModel(away, 'text', 'gpt-6.2-sol'), owners))
})

test('a voice runs on a realtime model or on an LLM of its own', () => {
  const voice = agent({}, { realtime_model: 'eleven_realtime_v1_max', reasoning_effort: null })
  assert.equal(modelInUse(voice.mine), 'eleven_realtime_v1_max')
  const mini = withModel(voice, 'voice', 'eleven_realtime_v1_mini')
  assert.deepEqual(mini, { ...voice.default, realtime_model: 'eleven_realtime_v1_mini' })
  const own = withModel({ ...voice, mine: mini }, 'voice', 'gemini-4-argon')
  assert.deepEqual([modelInUse(own), own.realtime_model, own.reasoning_effort], ['gemini-4-argon', null, 'low'])
  assert.ok(sameSettings(withModel({ ...voice, mine: own }, 'voice', 'eleven_realtime_v1_max'), voice.default))
})

test('the owner\'s backups step in for a model ElevenLabs picks none for', () => {
  const grok = (mine: Partial<ElevenLabsSettings>) => {
    const { models, ...rest } = agent(mine)
    return withModel({ ...rest, models: [...models, { ...model('grok-4.7', ['low', 'medium', 'high', 'xhigh']), billed_by: 'xAI' }] }, 'text', 'grok-4.7')
  }
  assert.deepEqual(grok({ backup_llm_config: { preference: 'default' } }), { ...owners, llm: 'grok-4.7', reasoning_effort: 'xhigh' })
  // A person's own order stays, and so does none at all.
  const own = { preference: 'override' as const, order: ['claude-haiku-4-5'] }
  assert.deepEqual(grok({ backup_llm_config: own }).backup_llm_config, own)
  assert.deepEqual(grok({ backup_llm_config: { preference: 'disabled' } }).backup_llm_config, { preference: 'disabled' })
})

test('backups step in in the order they were tapped, and none left is off', () => {
  let mine = withBackup({ ...owners, backup_llm_config: { preference: 'default' } }, 'gpt-5.5')
  mine = withBackup(mine, 'claude-haiku-4-5')
  assert.deepEqual(backupsOf(mine), ['gpt-5.5', 'claude-haiku-4-5'])
  mine = withBackup(withBackup(mine, 'gpt-5.5'), 'claude-haiku-4-5')
  assert.deepEqual(mine.backup_llm_config, { preference: 'disabled' })
})

test('no model backs itself up, and the owner\'s backups come back once theirs isn\'t in use', () => {
  const neon = withModel(agent(), 'text', 'gemini-4-neon')
  assert.deepEqual(backupsOf(neon), ['gemini-4-hydrogen'])
  assert.deepEqual(backupsOf(withModel(agent(neon), 'text', 'claude-haiku-4-5')), ['gemini-4-neon', 'gemini-4-hydrogen'])
  assert.ok(sameSettings(withModel(agent(neon), 'text', 'gpt-6.2-sol'), owners))
  // A person's own order only loses the model they take from it.
  const own = agent({ backup_llm_config: { preference: 'override', order: ['claude-haiku-4-5', 'gpt-5.5'] } })
  const taken = withModel(own, 'text', 'gpt-5.5')
  assert.deepEqual(backupsOf(taken), ['claude-haiku-4-5'])
  assert.deepEqual(backupsOf(withModel(agent(taken), 'text', 'gemini-4-neon')), ['claude-haiku-4-5'])
  // The only backup stays, and so do ElevenLabs' order and none at all.
  assert.deepEqual(backupsOf(withModel(agent(taken), 'text', 'claude-haiku-4-5')), ['claude-haiku-4-5'])
  assert.deepEqual(withModel(agent({ backup_llm_config: { preference: 'disabled' } }), 'text', 'gemini-4-neon').backup_llm_config, { preference: 'disabled' })
})
