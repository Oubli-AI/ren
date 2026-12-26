import assert from 'node:assert/strict'
import { test } from 'node:test'
import { globeAppLink, globeEmbedLink, globeViewFromToolPart } from './globe.ts'
import type { ToolPart } from './panel-stream.ts'

const url = 'http://localhost:4173/#v=2&lat=37.7140&lon=-122.3078'
const shown = { url, view: { camera: { lat: 37.714, lon: -122.3078 } } }
const part = (fields: Partial<ToolPart>): ToolPart => ({
  kind: 'tool', key: 'k', id: 't1', name: 'globe_show_in_gods_eye_view', path: [], progress: [], finished: true,
  input: { area: { place: 'San Francisco Bay' } }, ...fields,
})
const text = [{ type: 'text', text: 'Open San Francisco Bay' }, { type: 'text', text: JSON.stringify(shown) }]

test('a shown view is found in structured content, text blocks, joined text and an ElevenLabs payload', () => {
  const results: Partial<ToolPart>[] = [
    { structuredContent: shown },
    { output: text },
    { output: `Open San Francisco Bay\n${JSON.stringify(shown)}`, input: '{"area":{"place":"San Francisco Bay"}}' },
    { name: 'oubli-globe_show_in_gods_eye_view', output: JSON.stringify({ content: text, structuredContent: shown, isError: false }) },
  ]
  for (const fields of results) {
    const view = globeViewFromToolPart(part(fields))
    assert.equal(view?.title, 'San Francisco Bay')
    assert.equal(view?.url, url)
    assert.equal(view?.shown, true)
    assert.deepEqual(view?.result.structuredContent, shown)
  }
})

test('a data tool offers the view of its answer without showing it', () => {
  const view = globeViewFromToolPart(part({ name: 'globe_get_earthquakes', input: {}, structuredContent: { view: { layers: ['earthquakes'], url }, total: 2 } }))
  assert.equal(view?.url, url)
  assert.equal(view?.shown, false)
  assert.equal(view?.title, 'Globe')
})

test('other tools, unfinished calls and answers without a view have none', () => {
  assert.equal(globeViewFromToolPart(part({ name: 'brave_web_search', structuredContent: shown })), null)
  assert.equal(globeViewFromToolPart(part({ finished: false, structuredContent: shown })), null)
  assert.equal(globeViewFromToolPart(part({ output: 'invalid_arguments', structuredContent: { error: 'invalid_arguments' } })), null)
})

test('globeAppLink: its loopback links open its whole app at the server, other links stay', () => {
  const base = 'https://216-225-199-26.sslip.io'
  assert.equal(globeAppLink('http://localhost:4173/?v=1&ll=48.85,2.35#x', base),
    'https://globe.216-225-199-26.sslip.io/?v=1&ll=48.85,2.35#x')
  assert.equal(globeAppLink('http://127.0.0.1:4173/view', base), 'https://globe.216-225-199-26.sslip.io/view')
  assert.equal(globeAppLink('https://example.com/', base), null)
  assert.equal(globeAppLink('not a link', base), null)
})

test('globeEmbedLink: its embed page at the view, on the server', () => {
  const base = 'https://216-225-199-26.sslip.io'
  assert.equal(globeEmbedLink(url, base), 'https://globe.216-225-199-26.sslip.io/?embed=1#v=2&lat=37.7140&lon=-122.3078')
  assert.equal(globeEmbedLink('https://example.com/', base), null)
})
