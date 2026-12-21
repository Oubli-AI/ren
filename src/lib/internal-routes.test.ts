import assert from 'node:assert/strict'
import test from 'node:test'
import { destinationForUrl, internalTitleForUrl, urlForDestination, type RenDestination } from './internal-routes.ts'

test('every Oubli destination has a distinct ron:// URL and round-trips to itself', () => {
  const destinations: RenDestination[] = ['home', 'discover', 'research', 'execute', 'documents', 'calendar', 'vibe', 'build', 'library']
  const urls = destinations.map(urlForDestination)
  assert.equal(new Set(urls).size, destinations.length)
  for (const destination of destinations) {
    const url = urlForDestination(destination)
    assert.equal(destinationForUrl(url), destination)
    assert.equal(destinationForUrl(`${url}/`), destination)
  }
})

test('new home tabs always resolve to home regardless of other destinations or external pages', () => {
  assert.equal(destinationForUrl('ron://home'), 'home')
  assert.equal(destinationForUrl(undefined), 'home')
  assert.equal(destinationForUrl('https://google.com'), null)
  assert.equal(destinationForUrl('ron://search?q=ren&level=low'), null)
  assert.equal(destinationForUrl('ron://read?url=https%3A%2F%2Fexample.com'), null)
  assert.equal(destinationForUrl('ron://research/session-123'), 'research')
  assert.equal(destinationForUrl('ron://documents/doc-1'), 'documents')
  assert.equal(destinationForUrl('ron://projects'), 'execute')
  assert.equal(destinationForUrl('ron://project/demo'), 'execute')
  assert.equal(destinationForUrl('ron://library?filter=game'), 'library')
})

test('internalTitleForUrl titles every internal destination cleanly', () => {
  assert.equal(internalTitleForUrl('ron://home'), 'Home')
  assert.equal(internalTitleForUrl('ron://discover'), 'Discover')
  assert.equal(internalTitleForUrl('ron://research'), 'Deep Research')
  assert.equal(internalTitleForUrl('ron://execute'), 'Execute')
  assert.equal(internalTitleForUrl('ron://documents'), 'Documents')
  assert.equal(internalTitleForUrl('ron://calendar'), 'Calendar')
  assert.equal(internalTitleForUrl('ron://vibe'), 'Vibe')
  assert.equal(internalTitleForUrl('ron://build'), 'Build')
  assert.equal(internalTitleForUrl('ron://library'), 'Library')
  assert.equal(internalTitleForUrl('ron://library?filter=mobile_app'), 'Library')
  assert.equal(internalTitleForUrl('ron://search?q=test'), 'Search')
})
