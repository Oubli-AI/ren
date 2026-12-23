import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { DiscoverItem } from './discover-feed'

const { answerImages, extractSearchView, itemImages, inlineCitations, isSearchToolCall, serverToolStep, splitServerToolCalls, reasoningSteps } = await import('./search-view.ts')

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

test("xAI's own tool calls: a sentence from their query or page, the page as a badge, a viewed picture as an image", () => {
  const step = (name: string, args: object) => serverToolStep({ id: 'c', name, arguments: JSON.stringify(args) })
  assert.equal(step('web_search', { query: 'starship height', num_results: 5 }).label, 'Searching the web for “starship height”')
  assert.equal(step('search_images', { image_description: 'starship' }).label, 'Searching for pictures of “starship”')
  assert.equal(step('x_keyword_search', {}).label, 'Searching X')
  assert.deepEqual([step('web_fetch', { url: 'https://www.nps.gov/arch', prompt: 'Trail facts' }).label, step('web_fetch', { url: 'https://www.nps.gov/arch', prompt: 'Trail facts' }).description], ['Reading nps.gov', 'Trail facts'])
  assert.deepEqual(step('browse_page', { url: 'https://www.spacex.com/vehicles/', instructions: 'Find the height' }),
    { label: 'Reading spacex.com', description: 'Find the height', pills: [{ label: 'spacex.com/vehicles', url: 'https://www.spacex.com/vehicles/' }], images: [] })
  assert.deepEqual(step('view_image', { image_url: 'https://i.example/1.jpg' }).images, [{ url: 'https://i.example/1.jpg' }])
})

test('reasoning splits at its bold headings', () => {
  assert.deepEqual(reasoningSteps('First.\n\n**Checking the park**\n\nTrail facts.\n\n**Photos**\n'),
    [{ body: 'First.' }, { label: 'Checking the park', body: 'Trail facts.' }, { label: 'Photos', body: '' }])
})

test("strands_xai's tool lines leave the answer's text and become its calls", () => {
  const text = '\n[xAI Tool: web_search({"query":"f(x) [draft]"})]\n\n[xAI Tool: code_execution({"code":"print(1)\\nprint(2)"})]\nIt is **tall**.'
  assert.deepEqual(splitServerToolCalls(text), { text: 'It is **tall**.', calls: [
    { id: 'call-0', name: 'web_search', arguments: '{"query":"f(x) [draft]"}' },
    { id: 'call-1', name: 'code_execution', arguments: '{"code":"print(1)\\nprint(2)"}' },
  ] })
})

test("an answer's Markdown pictures and inline citations", () => {
  const text = '![Starship on the pad](https://a.example/ship_(1).jpg) Tall.[[1]](https://spacex.com/s)[[2]](https://en.wikipedia.org/wiki/XAI_(company)) [[1]](https://spacex.com/s)'
  assert.deepEqual(answerImages(text), [{ url: 'https://a.example/ship_(1).jpg', caption: 'Starship on the pad' }])
  assert.deepEqual(inlineCitations(text), [
    { label: 'spacex.com', url: 'https://spacex.com/s' }, { label: 'en.wikipedia.org', url: 'https://en.wikipedia.org/wiki/XAI_(company)' }])
})

test("an Images tab's pictures", () => {
  const item: DiscoverItem = { kind: 'image', id: 'i', title: 'The arch', url: 'https://a.example/page', source: 'a.example', description: '',
    thumbnail: 'https://a.example/arch.jpg', favicon: null, published: null, age: null }
  assert.deepEqual(itemImages([item, { ...item, thumbnail: null }]), [{ url: 'https://a.example/arch.jpg', caption: 'The arch', originUrl: 'https://a.example/page' }])
  assert.deepEqual(itemImages(), [])
})
