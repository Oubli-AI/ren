import assert from 'node:assert/strict'
import { test } from 'node:test'
import { globeView } from './globe-view.ts'

const shown = { url: 'http://localhost:4173/#v=2&lat=40.7600&lon=-111.8900', view: { camera: { lat: 40.76, lon: -111.89 } }, issued_at: 1 }

test("a view asked of the globe's own tool carries its answer, and the link's own options after it", async (t) => {
  const input = { area: { lat: 40.76, lon: -111.89, radius_km: 1 } }
  const call = t.mock.method(globalThis, 'fetch', async () => Response.json({ content: [], structuredContent: shown }))
  const view = await globeView('Takashi', input, { sc: '0' })
  assert.deepEqual(JSON.parse(String(call.mock.calls[0]?.arguments[1]?.body)), { server: 'globe', name: 'show_in_gods_eye_view', arguments: input })
  assert.equal(view.title, 'Takashi')
  assert.deepEqual(view.part.structuredContent, { ...shown, url: `${shown.url}&sc=0` })
  assert.deepEqual((await globeView('Takashi', input)).part.structuredContent, shown)
})

test('a refused view is an error', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => Response.json({ content: [], isError: true }))
  await assert.rejects(globeView('Takashi', {}))
})
