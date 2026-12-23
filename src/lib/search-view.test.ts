import assert from 'node:assert/strict'
import { test } from 'node:test'

const { extractSearchView, isSearchToolCall } = await import('./search-view.ts')

test('a Quickwit search shows the words it searched for and its documents', () => {
  const input = { index: 'scholarly', body: { query: { bool: { must: [{ multi_match: { query: 'regenerative braking', fields: ['title', 'abstract'], type: 'best_fields' } }] } }, sort: ['_score'] } }
  const hits = { hits: { total: { value: 1, relation: 'eq' }, hits: [
    { _index: 'scholarly', _source: { title: 'Regenerative braking in e-bikes', url: 'https://doi.org/10.1/x', abstract: 'Energy recovered while braking.' } },
  ] } }
  assert.ok(isSearchToolCall('quickwit_search'))
  assert.ok(!isSearchToolCall('quickwit_list_indices'))
  const view = extractSearchView({ name: 'quickwit_search', input, output: [{ text: JSON.stringify(hits) }], finished: true, status: 'success' })
  assert.equal(view.title, 'Quickwit Search')
  assert.deepEqual(view.queries, ['regenerative braking'])
  assert.deepEqual(view.results, [{ label: 'Regenerative braking in e-bikes', url: 'https://doi.org/10.1/x', hint: 'Energy recovered while braking.' }])
  assert.equal(view.description, 'regenerative braking · 1 result')
})

test('places without a page are named, and an empty result is no result', () => {
  const place = { hits: { hits: [{ _source: { name: 'Caffe Vita', address: '1005 E Pike St' } }] } }
  assert.deepEqual(extractSearchView({ name: 'quickwit_search', output: place }).results, [{ label: 'Caffe Vita', url: undefined, hint: '1005 E Pike St' }])
  assert.deepEqual(extractSearchView({ name: 'quickwit_search', output: { hits: { hits: [] } } }).results, [])
})

test('image and video results carry their pictures', () => {
  const output = { results: [{ title: 'A clip', url: 'https://v.example/1', thumbnail: { src: 'https://i.example/1.jpg' } }] }
  for (const name of ['brave_image_search', 'brave_video_search']) {
    assert.deepEqual(extractSearchView({ name, output }).images, [{ url: 'https://i.example/1.jpg', caption: 'A clip', originUrl: 'https://v.example/1' }])
  }
})

test('Semantic Scholar tools: one paper per text block, and snippets under their paper', () => {
  const paper = (title: string) => ({ text: JSON.stringify({ title, url: `https://www.semanticscholar.org/paper/${title}`, abstract: 'A field.' }) })
  const search = extractSearchView({ name: 'semantic_scholar_search_papers_by_relevance', input: { keyword: 'graphene' }, output: [paper('one'), paper('two')], finished: true })
  assert.deepEqual([search.title, search.queries, search.results.map((result) => result.label)], ['Semantic Scholar', ['graphene'], ['one', 'two']])
  const snippets = extractSearchView({ name: 'semantic_scholar_snippet_search', input: { query: 'band gap' }, finished: true,
    output: [{ text: JSON.stringify({ data: [{ snippet: { text: 'The gap opens.' }, paper: { title: 'Bilayer graphene', corpusId: 1 } }] }) }] })
  const structured = extractSearchView({ name: 'semantic_scholar_search_papers_by_relevance', input: { keyword: 'graphene' }, finished: true,
    structuredContent: { result: [{ title: 'three', url: 'https://www.semanticscholar.org/paper/three' }] } })
  assert.deepEqual(structured.results.map((result) => result.label), ['three'])
  assert.deepEqual(snippets.results, [{ label: 'Bilayer graphene', url: undefined, hint: 'The gap opens.' }])
})
