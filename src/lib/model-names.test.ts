import assert from 'node:assert/strict'
import { test } from 'node:test'
import { byMaker, contextSize, levelName, makerOf, readableModelName } from './model-names.ts'

test('a model id reads as its name', () => {
  const names: Record<string, string> = {
    'mistral-5-flash': 'Mistral 5 Flash', 'claude-opus-4-6': 'Claude Opus 4.6', 'gpt-6.2-sol': 'GPT 6.2 Sol',
    'z-ai/glm-5.3-flash': 'GLM 5.3 Flash', 'minimaxai/minimax-m3.1-flash': 'MiniMax M3.1 Flash', 'music_v2_5': 'Music V2.5',
    'gemini-4-argon': 'Gemini 4 Argon',
    'openai/gpt-oss-120b': 'GPT OSS 120B', 'google/gemma-4-26B-A4B-it': 'Gemma 4 26B A4B IT', 'mistralai/mistral-large-4-1t-a52b': 'Mistral Large 4 1T A52B',
    'nvidia/nemotron-3.5-bolt-e4b': 'Nemotron 3.5 Bolt E4B', 'poolside/laguna-xs-2.1': 'Laguna XS 2.1',
    // As Mistral lists other companies' models, and the ones somebody tuned there.
    'zai-glm-5-3-flash': 'GLM 5.3 Flash', 'deepseek-v4-1-flash-1017': 'DeepSeek V4.1 Flash 1017',
    'ft:mistral-small-latest:1a2b3c4d:20250811:5e6f7a8b': 'Mistral Small Latest Tuned 2025-08-11',
    // Without the dot of their version, as ElevenLabs lists them.
    'qwen36-35b-a3b': 'Qwen3.6 35B A3B', 'qwen35-397b-a17b': 'Qwen3.5 397B A17B', 'qwen4-35b-a3b': 'Qwen4 35B A3B', 'qwen3-4b': 'Qwen3 4B',
    'glm-52': 'GLM 5.2', 'deepseek-v41-flash': 'DeepSeek V4.1 Flash', 'deepseek-v41-flash-1214': 'DeepSeek V4.1 Flash 1214',
    'nemotron-35-super-vl-nvfp4': 'Nemotron 3.5 Super VL NVFP4',
    // Fixed releases keep their day.
    'gpt-5.5-2026-04-23': 'GPT 5.5 2026-04-23', 'claude-haiku-4-5@20251001': 'Claude Haiku 4.5 2025-10-01',
  }
  for (const [id, name] of Object.entries(names)) assert.equal(readableModelName(id), name)
})

test('a model belongs to whoever its id names, else to the company it is listed under', () => {
  assert.deepEqual(makerOf('gpt-6.2-sol'), { id: 'openai', name: 'OpenAI' })
  assert.deepEqual(makerOf('zai-glm-5-3-flash', 'mistral'), { id: 'zai', name: 'Z.ai' })
  assert.deepEqual(makerOf('nvidia/llama-3.1-nemoguard-8b-topic-control', 'nim'), { id: 'nvidia', name: 'NVIDIA' })
  assert.deepEqual(makerOf('labs-leanstral-2603', 'mistral'), { id: 'mistral', name: 'Mistral' })
  assert.deepEqual(makerOf('ft:mistral-small-latest:1a2b3c4d:20250811:5e6f7a8b'), { id: 'mistral', name: 'Mistral' })
  assert.deepEqual(makerOf('stepfun-ai/step-5-preview', 'nim'), { id: 'stepfun-ai', name: 'StepFun' })
  assert.deepEqual(makerOf('ibm/granite-5'), { id: 'ibm', name: 'IBM' })
})

test('models stand under their makers, most first, single ones together at the end', () => {
  const models = ['glm-52', 'gpt-5.5', 'claude-opus-5', 'qwen3-4b', 'claude-haiku-5-5', 'gpt-6.2-sol', 'gpt-6.3-astra'].map((id) => ({ id, maker: makerOf(id) }))
  assert.deepEqual(byMaker(models).map(({ maker, models: made }) => [maker?.name, made.map(({ id }) => id)]), [
    ['OpenAI', ['gpt-5.5', 'gpt-6.2-sol', 'gpt-6.3-astra']], ['Anthropic', ['claude-opus-5', 'claude-haiku-5-5']], [undefined, ['glm-52', 'qwen3-4b']],
  ])
})

test('sizes and levels read as words', () => {
  assert.deepEqual([272_000, 131_072, 1_000_000, 1_048_576, 2_500_000].map(contextSize), ['272K', '131K', '1M', '1M', '2.5M'])
  assert.deepEqual(['xhigh', 'max', 'standard'].map(levelName), ['Extra high', 'Max', 'Standard'])
})
