import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  DeepResearchSSEParser,
  SQUAD_OUTCOMES,
  cancelDeepResearchRun,
  deleteDeepResearchRun,
  emptyDeepResearchSnapshot,
  fetchDeepResearchStatus,
  fetchReportDocument,
  getDeepResearchRun,
  listDeepResearchRuns,
  normalizeDeepResearchSnapshot,
  parseResearchUrl,
  reduceDeepResearchEvent,
  researchDepth,
  researchUrl,
  resolveResearchArtifactUrl,
  saveReportDocument,
  startDeepResearchRun,
  streamDeepResearchEvents,
  type DeepResearchEvent,
  type DeepResearchSnapshot,
} from './deep-research-api.ts'

type StreamEvent = DeepResearchEvent['event']

const jsonResponse = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

function run(events: StreamEvent[], from = emptyDeepResearchSnapshot('dr-1')): DeepResearchSnapshot {
  return events.reduce(
    (state, event, index) => reduceDeepResearchEvent(state, { sequence: from.sequence + index + 1, event }),
    from,
  )
}

const SWARM_USE = {
  toolUseId: 'research_swarm',
  name: 'swarm',
  input: { task: 'Research the supply chain', agents: [{ name: 'researcher', instructions: 'Find primary sources.' }, { name: 'fact_checker' }] },
}
const GRAPH_USE = {
  toolUseId: 'report_graph',
  name: 'graph',
  input: { task: 'Write the report', nodes: [{ name: 'outliner' }, { name: 'writer' }], edges: [{ from_node: 'outliner', to_node: 'writer' }] },
}
/** `event` as the lead's `swarm` call streams it. */
const inSwarm = (event: StreamEvent): StreamEvent => ({ tool_stream_event: { tool_use: SWARM_USE, data: event } })
/** `event` as the lead's `graph` call streams it. */
const inGraph = (event: StreamEvent): StreamEvent => ({ tool_stream_event: { tool_use: GRAPH_USE, data: event } })

const meta = {
  session_id: 'dr-101',
  user_id: 'user-7',
  query: 'Solid-state battery supply chain 2026',
  context: 'Focus on electrolyte scaling',
  title: 'Solid-state battery supply chain 2026',
  depth: 'max',
  status: 'running',
  active: true,
  created_at: '2026-11-17T10:00:00Z',
  updated_at: '2026-11-17T10:00:00Z',
  completed_at: null,
  selection: { provider: 'telnyx', model_id: 'moonshotai/Kimi-K3.1-Pro', reasoning_effort: null },
  error: null,
}

test('parseResearchUrl and researchUrl round-trip internal research addresses', () => {
  assert.deepEqual(parseResearchUrl('ron://research'), { sessionId: null })
  assert.deepEqual(parseResearchUrl('ron://research/'), { sessionId: null })
  assert.deepEqual(parseResearchUrl('ron://research/dr-session-42'), { sessionId: 'dr-session-42' })
  assert.deepEqual(parseResearchUrl('ron://research/dr%2Fencoded-99/?view=trace'), { sessionId: 'dr/encoded-99' })
  assert.equal(parseResearchUrl('ron://home'), null)
  assert.equal(parseResearchUrl('https://example.com/research'), null)
  assert.equal(parseResearchUrl(null), null)

  assert.equal(researchUrl(), 'ron://research')
  assert.equal(researchUrl('  '), 'ron://research')
  assert.equal(researchUrl('dr/encoded 99'), 'ron://research/dr%2Fencoded%2099')
})

test('the REST helpers call /deep-research/* and read the run back', async () => {
  const calls: { url: string; method: string; body: string }[] = []
  const fetcher: typeof fetch = async (input, init) => {
    const url = String(input)
    const method = init?.method ?? 'GET'
    calls.push({ url, method, body: typeof init?.body === 'string' ? init.body : '' })
    if (url.endsWith('/deep-research/status')) {
      return jsonResponse({ available: true, default_selection: meta.selection, depths: ['high'] })
    }
    if (url.endsWith('/deep-research/runs') && method === 'POST') return jsonResponse(meta)
    if (url.includes('/deep-research/runs?')) return jsonResponse({ runs: [{ ...meta, status: 'completed', active: false }] })
    if (url.includes('/runs/dr-101/cancel')) return jsonResponse({ ...meta, status: 'cancelled', active: false })
    if (url.includes('/runs/dr-101?') && method === 'GET') {
      return jsonResponse({
        ...meta,
        status: 'completed',
        active: false,
        events: [{ type: 'multiagent_node_start', node_id: 'research_swarm', node_type: 'multiagent' }],
        files: ['report.md', 'report.pdf', 'slides.md', 'slides/index.html', 'slides.pdf'],
        report_markdown: '# Dossier',
        slidev_markdown: '# Deck',
      })
    }
    if (url.includes('/runs/dr-101/document?') && method === 'GET') {
      return jsonResponse({ title: 'Dossier', content: '<p>Costs fell[1].</p>', document_id: null })
    }
    if (url.includes('/runs/dr-101/document?') && method === 'POST') {
      return jsonResponse({ ...meta, status: 'completed', active: false, document_id: 'doc-9' })
    }
    if (url.includes('/runs/dr-101?') && method === 'DELETE') return jsonResponse({ deleted: true })
    return jsonResponse({ detail: 'Not found' }, 404)
  }
  const options = { baseUrl: 'http://localhost:8765/', fetcher }

  const status = await fetchDeepResearchStatus(options)
  assert.equal(status.available, true)
  assert.equal(status.default_selection.provider, 'telnyx')
  assert.deepEqual(status.depths, ['high'])

  const started = await startDeepResearchRun(
    { query: '  Solid-state battery supply chain 2026  ', user_id: 'user-7', depth: 'max', outcomes: ['report', 'deck'], context: ' Focus ' },
    options,
  )
  assert.deepEqual([started.session_id, started.depth, started.status, started.active], ['dr-101', 'max', 'running', true])
  assert.ok(calls[1])
  assert.deepEqual(JSON.parse(calls[1].body), {
    query: 'Solid-state battery supply chain 2026',
    user_id: 'user-7',
    depth: 'max',
    outcomes: ['report', 'deck'],
    context: 'Focus',
    provider: null,
    model_id: null,
    reasoning_effort: null,
  })

  const runs = await listDeepResearchRuns('user-7', options)
  assert.deepEqual(runs.map((item) => [item.session_id, item.status]), [['dr-101', 'completed']])
  assert.ok(calls[2])
  assert.match(calls[2].url, /user_id=user-7$/)

  const opened = await getDeepResearchRun('dr-101', 'user-7', options)
  assert.ok(opened.nodes["research_swarm"])
  assert.equal(opened.nodes["research_swarm"].status, 'executing')
  assert.equal(opened.report_markdown, '# Dossier')
  assert.deepEqual(opened.artifacts, {
    report_pdf_url: '/deep-research/runs/dr-101/artifacts/report.pdf',
    report_markdown_url: '/deep-research/runs/dr-101/artifacts/report.md',
    slidev_preview_url: '/deep-research/runs/dr-101/artifacts/slides/',
    slidev_pdf_url: '/deep-research/runs/dr-101/artifacts/slides.pdf',
    slidev_markdown_url: '/deep-research/runs/dr-101/artifacts/slides.md',
    podcast_url: null,
    podcast_audio_url: null,
    round_table_url: null,
  })

  // A cancel answers the run's meta; the events folded so far stay.
  const cancelled = await cancelDeepResearchRun('dr-101', 'user-7', options, opened)
  assert.deepEqual([cancelled.status, cancelled.active], ['cancelled', false])
  assert.ok(cancelled.nodes["research_swarm"])
  assert.equal(cancelled.nodes["research_swarm"].status, 'executing')
  assert.equal(cancelled.report_markdown, '# Dossier')

  // The report as a Document page, and the page it was saved as on the run.
  assert.deepEqual(await fetchReportDocument('dr-101', 'user-7', options), {
    title: 'Dossier',
    content: '<p>Costs fell[1].</p>',
    document_id: null,
  })
  assert.equal(opened.document_id, null)
  const saved = await saveReportDocument('dr-101', 'doc-9', 'user-7', options, opened)
  const saveCall = calls[calls.length - 1]
  assert.ok(saveCall)
  assert.deepEqual(JSON.parse(saveCall.body), { document_id: 'doc-9', sheet: false })
  assert.equal(saved.document_id, 'doc-9')
  assert.equal(saved.report_markdown, '# Dossier')

  await deleteDeepResearchRun('dr-101', 'user-7', options)
  const deleteCall = calls[calls.length - 1]
  assert.ok(deleteCall)
  assert.equal(deleteCall.method, 'DELETE')

  await assert.rejects(getDeepResearchRun('dr-404', 'user-7', options), /HTTP 404: Not found/)
})

test('the build outcomes come from the backend, and a run carries the app it listed', async () => {
  const application = {
    id: 'app-1a2b3c4d5e',
    name: 'Tide',
    kind: 'android',
    location: '/config/workspace/tide/app/build/outputs/apk/debug/app-debug.apk',
    description: 'Tide times for a saved beach.',
    created_at: 1795300000.5,
  }
  const built = { ...meta, outcomes: ['website', 'mobile_app'], status: 'completed', active: false }
  const fetcher: typeof fetch = async (input, init) => {
    const url = String(input)
    if (url.endsWith('/deep-research/status')) {
      return jsonResponse({
        available: true,
        default_selection: meta.selection,
        depths: ['medium'],
        outcomes: [...SQUAD_OUTCOMES, 'hologram'],
        unavailable: { podcast: 'Needs a Deepgram key.' },
      })
    }
    if (url.includes('/runs/dr-101/cancel')) return jsonResponse(built)
    if (init?.method === 'POST') return jsonResponse({ ...built, applications: { mobile_app: { ...application, kind: 'ios' } } })
    return jsonResponse({ ...built, events: [], files: [], applications: { mobile_app: application }, grid_json: '{"title": "Tides", "sheets": []}' })
  }
  const options = { baseUrl: 'http://localhost:8765/', fetcher }

  // The picker offers what the backend lists, and says what the others need.
  const status = await fetchDeepResearchStatus(options)
  assert.deepEqual(status.outcomes, SQUAD_OUTCOMES)
  assert.deepEqual(status.unavailable, { podcast: 'Needs a Deepgram key.' })

  const opened = await getDeepResearchRun('dr-101', 'user-7', options)
  assert.deepEqual(opened.outcomes, ['website', 'mobile_app'])
  assert.deepEqual(opened.applications, { mobile_app: application })
  assert.deepEqual(emptyDeepResearchSnapshot('dr-102').applications, {})
  // A spreadsheet's run carries grid.json as its team wrote it.
  assert.equal(opened.grid_json, '{"title": "Tides", "sheets": []}')
  assert.equal(emptyDeepResearchSnapshot('dr-102').grid_json, '')

  // A meta without the app keeps the one the run had; an app of a kind Oubli doesn't list is none.
  assert.deepEqual((await cancelDeepResearchRun('dr-101', 'user-7', options, opened)).applications, { mobile_app: application })
  assert.deepEqual((await saveReportDocument('dr-101', 'doc-9', 'user-7', options, opened)).applications, {})
})

test('the SSE parser takes any chunk split and streamDeepResearchEvents ends on the run frame', async () => {
  const frames = [
    'id: 1\ndata: {"type":"multiagent_node_start","node_id":"research_swarm","node_type":"multiagent"}\n\n',
    ': keep-alive\n\n',
    'id: 2\ndata: {"type":"multiagent_handoff","from_node_ids":["researcher"],"to_node_ids":["fact_checker"],"message":"Check it"}\n\n',
    `event: run\ndata: ${JSON.stringify({ ...meta, status: 'completed', active: false })}\n\n`,
  ].join('')

  const seen: DeepResearchEvent[] = []
  const runs: Record<string, unknown>[] = []
  const parser = new DeepResearchSSEParser((event) => seen.push(event), (value) => runs.push(value))
  for (let i = 0; i < frames.length; i += 7) parser.push(frames.slice(i, i + 7))
  parser.push('', true)
  assert.deepEqual(seen.map((event) => [event.sequence, event.event["type"]]), [
    [1, 'multiagent_node_start'],
    [2, 'multiagent_handoff'],
  ])
  assert.ok(runs[0])
  assert.equal(runs[0]["status"], 'completed')

  const requested: string[] = []
  const fetcher: typeof fetch = async (input) => {
    requested.push(String(input))
    return new Response(frames, { headers: { 'Content-Type': 'text/event-stream' } })
  }
  const streamed: number[] = []
  const result = await streamDeepResearchEvents('dr-101', 'user-7', {
    baseUrl: 'http://localhost:8765',
    fetcher,
    after: 0,
    onEvent: (event) => streamed.push(event.sequence),
  })
  assert.deepEqual(result, { finished: true, lastSequence: 2 })
  assert.deepEqual(streamed, [1, 2])
  assert.equal(requested[0], 'http://localhost:8765/deep-research/runs/dr-101/events?user_id=user-7&after=0')
})

test('the graph and swarm calls of the lead draw the formation, and their nodes fold under it, once per event', () => {
  const state = run([
    { data: 'Planning the team.' },
    inSwarm({ type: 'multiagent_node_start', node_id: 'researcher', node_type: 'agent' }),
    inSwarm({ type: 'multiagent_node_stream', node_id: 'researcher', event: { data: 'Found the filings.' } }),
    inSwarm({ type: 'multiagent_handoff', from_node_ids: ['researcher'], to_node_ids: ['fact_checker'], message: 'Check the claims.' }),
    inSwarm({ type: 'multiagent_node_stop', node_id: 'researcher', node_result: { status: 'completed', execution_time: 4000 } }),
    inSwarm({ type: 'multiagent_node_start', node_id: 'fact_checker', node_type: 'agent' }),
    inSwarm({
      type: 'multiagent_node_stop',
      node_id: 'fact_checker',
      node_result: { status: 'failed', execution_time: 10, result: { type: 'exception', message: 'Telnyx 403' } },
    }),
    inGraph({ type: 'multiagent_node_start', node_id: 'writer', node_type: 'agent' }),
  ])

  assert.equal(state.sequence, 8)
  assert.deepEqual(state.formation.nodes.map((node) => [node.id, node.label, node.kind]), [
    ['lead', 'Lead', 'agent'],
    ['research_swarm', 'Swarm', 'swarm'],
    ['report_graph', 'Graph', 'graph'],
  ])
  assert.deepEqual(state.formation.edges, [{ from: 'lead', to: 'research_swarm' }, { from: 'lead', to: 'report_graph' }])
  const swarm = state.formation.nodes[1]
  assert.equal(swarm?.description, 'Research the supply chain')
  assert.deepEqual(swarm?.children?.map((node) => [node.id, node.description]), [
    ['researcher', 'Find primary sources.'],
    ['fact_checker', undefined],
  ])
  const graph = state.formation.nodes[2]
  assert.deepEqual(graph?.children?.map((node) => node.id), ['outliner', 'writer'])
  assert.deepEqual(graph?.edges, [{ from: 'outliner', to: 'writer' }])

  const lead = state.nodes['lead']
  const researcher = state.nodes['research_swarm/researcher']
  const factChecker = state.nodes['research_swarm/fact_checker']
  assert.ok(lead && researcher && factChecker)
  assert.equal(lead.status, 'executing')
  assert.equal(lead.streaming_text, 'Planning the team.')
  assert.equal(researcher.status, 'completed')
  assert.equal(researcher.node_type, 'agent')
  assert.equal(researcher.streaming_text, 'Found the filings.')
  assert.equal(factChecker.error, 'Telnyx 403')
  assert.equal(state.nodes['report_graph/writer']?.status, 'executing')
  assert.deepEqual(state.completed_nodes, ['research_swarm/researcher'])
  assert.deepEqual(state.failed_nodes, ['research_swarm/fact_checker'])
  assert.deepEqual(state.execution_order, ['research_swarm/researcher', 'research_swarm/fact_checker', 'report_graph/writer'])
  assert.deepEqual(state.handoffs.map((h) => [h.from_node, h.to_node, h.message, h.node_path]), [
    ['researcher', 'fact_checker', 'Check the claims.', ['research_swarm']],
  ])
  assert.deepEqual(state.active_node_path, ['report_graph', 'writer'])

  // An event already folded is skipped: a reconnect that replays it changes nothing.
  assert.equal(reduceDeepResearchEvent(state, { sequence: 8, event: { data: 'again' } }), state)
})

test('a run is folded from its saved events, and a cancelled node keeps its message', () => {
  const snapshot = normalizeDeepResearchSnapshot({
    ...meta,
    status: 'cancelled',
    active: false,
    events: [
      { type: 'multiagent_node_start', node_id: 'research_swarm', node_type: 'multiagent' },
      { type: 'multiagent_node_cancel', node_id: 'research_swarm', message: 'Cancelled by the user.' },
    ],
    files: [],
  })
  assert.equal(snapshot.sequence, 2)
  assert.equal(snapshot.status, 'cancelled')
  assert.ok(snapshot.nodes["research_swarm"])
  assert.equal(snapshot.nodes["research_swarm"].status, 'cancelled')
  assert.equal(snapshot.nodes["research_swarm"].error, 'Cancelled by the user.')
  assert.deepEqual(snapshot.active_node_path, [])
  assert.equal(snapshot.artifacts.report_pdf_url, null)
  assert.equal(snapshot.selection.model_id, 'moonshotai/Kimi-K3.1-Pro')
})

test('resolveResearchArtifactUrl adds the user and the download flag', () => {
  assert.equal(
    resolveResearchArtifactUrl('/deep-research/runs/dr-1/artifacts/report.pdf', 'user-7', { baseUrl: 'http://localhost:8765/' }),
    'http://localhost:8765/deep-research/runs/dr-1/artifacts/report.pdf?user_id=user-7',
  )
  assert.equal(
    resolveResearchArtifactUrl('deep-research/runs/dr-1/artifacts/slides.pdf', 'user-7', { baseUrl: 'http://localhost:8765', download: true }),
    'http://localhost:8765/deep-research/runs/dr-1/artifacts/slides.pdf?user_id=user-7&download=true',
  )
  assert.equal(resolveResearchArtifactUrl('  ', 'user-7'), null)

})

test('backgrounded subagent and tool calls stay running on dispatch, stream live child events, and settle cleanly', () => {
  const state = run([
    // The lead dispatches subagent, which the harness always runs in the background
    {
      message: {
        role: 'assistant',
        content: [{ toolUse: { toolUseId: 'sub-1', name: 'subagent', input: { task: 'Fetch benchmark numbers' } } }],
      },
    },
    {
      message: {
        role: 'user',
        content: [{ toolResult: { toolUseId: 'sub-1', status: 'success', content: [{ text: 'Background task dispatched.\n\nTask ID: bg-sub-1\nTool: subagent\nStatus: working' }] } }],
      },
    },
    // Inside sub-1, child dispatches a background firecrawl_scrape, which stays running on dispatch ack, then is cancelled
    {
      tool_stream_event: {
        tool_use: { toolUseId: 'sub-1', name: 'subagent', input: { task: 'Fetch benchmark numbers' } },
        data: {
          message: {
            role: 'assistant',
            content: [{ toolUse: { toolUseId: 'scr-1', name: 'firecrawl_scrape', input: { url_to_scrape: 'https://hung.example', _background_execution: true } } }],
          },
        },
      },
    },
    {
      tool_stream_event: {
        tool_use: { toolUseId: 'sub-1', name: 'subagent', input: { task: 'Fetch benchmark numbers' } },
        data: {
          message: {
            role: 'user',
            content: [{ toolResult: { toolUseId: 'scr-1', status: 'success', content: [{ text: 'Background task dispatched.\n\nTask ID: bg-scr-1\nTool: firecrawl_scrape\nStatus: working' }] } }],
          },
        },
      },
    },
    {
      tool_stream_event: {
        tool_use: { toolUseId: 'sub-1', name: 'subagent', input: { task: 'Fetch benchmark numbers' } },
        data: {
          message: {
            role: 'assistant',
            content: [{ toolUse: { toolUseId: 'bg-scr-1', name: 'manage_background_task', input: { mode: 'get', task_id: 'bg-scr-1' } } }],
          },
        },
      },
    },
    {
      tool_stream_event: {
        tool_use: { toolUseId: 'sub-1', name: 'subagent', input: { task: 'Fetch benchmark numbers' } },
        data: {
          message: {
            role: 'user',
            content: [{ toolResult: { toolUseId: 'bg-scr-1', status: 'success', content: [{ json: { task_id: 'bg-scr-1', tool_use_id: 'scr-1', status: 'cancelled', error: { type: 'cancelled', message: 'Cancelled hung scrape' } } }] } }],
          },
        },
      },
    },
    {
      tool_stream_event: {
        tool_use: { toolUseId: 'sub-1', name: 'subagent', input: { task: 'Fetch benchmark numbers' } },
        data: { data: 'Threshold is 1.0%.' },
      },
    },
    // The lead receives sub-1's synthetic settlement
    {
      message: {
        role: 'assistant',
        content: [{ toolUse: { toolUseId: 'bg-sub-1', name: 'manage_background_task', input: { mode: 'get', task_id: 'bg-sub-1' } } }],
      },
    },
    {
      message: {
        role: 'user',
        content: [{ toolResult: { toolUseId: 'bg-sub-1', status: 'success', content: [{ json: { task_id: 'bg-sub-1', tool_use_id: 'sub-1', status: 'completed' } }, { text: 'Threshold is 1.0%.' }] } }],
      },
    },
  ])

  const lead = state.nodes['lead']
  assert.ok(lead)
  assert.equal(lead.skill_invocations.length, 1)
  const sub = lead.skill_invocations[0]
  assert.ok(sub)
  assert.equal(sub.id, 'sub-1')
  assert.equal(sub.status, 'completed')
  assert.equal(sub.output_text, 'Threshold is 1.0%.')
  assert.deepEqual(sub.tools.map((tc) => [tc.id, tc.status, tc.output]), [
    ['scr-1', 'failed', 'Cancelled hung scrape'],
  ])
})

test('Deep Research HTTP requests attach no default timeout AbortSignal', async () => {
  const capturedInits: Array<RequestInit | undefined> = []
  const fetcher: typeof fetch = async (_input, init) => {
    capturedInits.push(init)
    return jsonResponse({ enabled: true, configured: true })
  }

  await fetchDeepResearchStatus({ baseUrl: 'http://127.0.0.1:8765', fetcher })
  assert.equal(capturedInits.length, 1)
  assert.equal(capturedInits[0]?.signal, undefined)

  const controller = new AbortController()
  await fetchDeepResearchStatus({ baseUrl: 'http://127.0.0.1:8765', fetcher, signal: controller.signal })
  assert.equal(capturedInits.length, 2)
  assert.equal(capturedInits[1]?.signal, controller.signal)
})

test('a depth kept or sent as ultra is max; the levels are fast to max', () => {
  assert.equal(researchDepth('ultra'), 'max')
  assert.equal(researchDepth('xhigh'), 'xhigh')
  assert.equal(researchDepth('exhaustive'), undefined)
})

test('a team is drawn from its plan, its agents keep every tool call, and a plan told again loses nothing', () => {
  const inTeam = (data: Record<string, unknown>) => ({
    tool_stream_event: { tool_use: { toolUseId: 'team-1', name: 'form_team' }, data },
  })
  const inStep = (node: string, event: Record<string, unknown>) => ({ type: 'multiagent_node_stream', node_id: node, event })
  const step = (name: string, rest: Record<string, unknown> = {}) => ({
    name, description: `Does ${name}`, system_prompt: 'You are the expert.', user_prompt: 'Do it.', tools: ['web_search'],
    skill: '', makes: '', formation: '', specialist: '', starts_after: [], sign_off: false, ...rest,
  })
  const plan = [
    inTeam({
      type: 'formation_planned', path: [], name: 'filing_review', kind: 'workflow', connections: [
        { from_step: 'check', to_step: 'research', when_output_contains: 'REDO' },
      ],
      steps: [step('research', { formation: 'desk' }), step('check', { sign_off: true }), step('write', { makes: 'report', skill: 'docx' })],
    }),
    inTeam({ type: 'formation_planned', path: ['research'], name: 'desk', kind: 'swarm', connections: [], steps: [step('finder'), step('checker')] }),
  ]
  const events = [
    ...plan,
    inTeam({ type: 'multiagent_node_start', node_id: 'research', node_type: 'multiagent' }),
    inTeam(inStep('research', { type: 'multiagent_node_start', node_id: 'finder', node_type: 'agent' })),
    inTeam(inStep('research', inStep('finder', { data: 'Looking.' }))),
    inTeam(inStep('research', inStep('finder', {
      message: { role: 'assistant', content: [{ toolUse: { toolUseId: 't-1', name: 'web_search', input: { query: 'filings' } } }] },
    }))),
    inTeam(inStep('research', inStep('finder', {
      message: { role: 'user', content: [{ toolResult: { toolUseId: 't-1', status: 'success', content: [{ text: 'Ten filings.' }] } }] },
    }))),
    inTeam(inStep('research', inStep('finder', {
      message: { role: 'assistant', content: [{ toolUse: { toolUseId: 's-1', name: 'use_skill', input: { agent_type: 'pdf', task: 'Read it' } } }] },
    }))),
    inTeam(inStep('research', { type: 'multiagent_handoff', from_node_ids: ['finder'], to_node_ids: ['checker'], message: 'Check these ten.' })),
    inTeam({ type: 'multiagent_node_interrupt', node_id: 'check' }),
    inTeam({ type: 'sign_off', path: [], node_id: 'check', approved: true, answer: 'Yes' }),
  ]
  const state = run([...events, ...plan])

  const team = state.formation.nodes[0]
  assert.ok(team)
  assert.equal(state.formation.nodes.length, 1)
  assert.deepEqual([team.id, team.label, team.kind], ['team-1', 'Filing Review', 'workflow'])
  assert.deepEqual(team.children?.map((child) => [child.id, child.kind, child.skill, child.design?.makes, child.design?.sign_off]), [
    ['research', 'swarm', undefined, '', false],
    ['check', 'agent', undefined, '', true],
    ['write', 'agent', 'docx', 'report', false],
  ])
  assert.deepEqual(team.edges, [
    { from: 'research', to: 'check' }, { from: 'check', to: 'write' }, { from: 'check', to: 'research', when: 'REDO' },
  ])
  const desk = team.children?.[0]
  assert.deepEqual(desk?.children?.map((child) => child.id), ['finder', 'checker'])
  // The swarm's own handoff is the line between its agents.
  assert.deepEqual(desk?.edges, [{ from: 'finder', to: 'checker' }])
  assert.deepEqual(state.handoffs.map((h) => [h.from_node, h.to_node, h.message]), [['finder', 'checker', 'Check these ten.']])

  const finder = state.nodes['team-1/research/finder']
  assert.ok(finder)
  assert.deepEqual(finder.tools.map((tool) => [tool.tool_name, tool.input, tool.status, tool.output]), [
    ['web_search', { query: 'filings' }, 'completed', 'Ten filings.'],
  ])
  assert.deepEqual(finder.activity.map((part) => part.kind), ['text', 'tool', 'skill'])
  assert.deepEqual(finder.skill_invocations.map((skill) => [skill.skill_name, skill.task]), [['pdf', 'Read it']])
  assert.deepEqual(state.nodes['team-1/check']?.sign_off, { approved: true, answer: 'Yes' })
  assert.equal(state.nodes['lead'], undefined)
})

test("Strands' own graph is drawn from its call, a swarm an agent starts stands beside that agent, and the next team follows", () => {
  const call = (id: string, name: string, data: Record<string, unknown>, input?: Record<string, unknown>) => ({
    tool_stream_event: { tool_use: { toolUseId: id, name, ...(input ? { input } : {}) }, data },
  })
  const inNode = (node: string, event: Record<string, unknown>) => ({ type: 'multiagent_node_stream', node_id: node, event })
  const start = (node: string) => ({ type: 'multiagent_node_start', node_id: node, node_type: 'agent' })
  const swarm = { task: 'Find it', agents: [{ name: 'finder', instructions: 'Find.' }, { name: 'checker', instructions: 'Check.' }] }
  const state = run([
    call('g-1', 'graph', start('research'), {
      task: 'A filing review',
      nodes: [
        { name: 'research', instructions: 'You run the research desk.', tools: ['swarm'] },
        { name: 'write', instructions: 'You write.', agent_type: 'report', tools: ['web_search'] },
        { name: 'read', instructions: 'You read.', agent_type: 'pdf' },
      ],
      edges: [{ from_node: 'research', to_node: 'write' }],
    }),
    call('g-1', 'graph', inNode('research', { message: { role: 'assistant', content: [{ toolUse: { toolUseId: 's-1', name: 'swarm', input: swarm } }] } })),
    call('g-1', 'graph', inNode('research', call('s-1', 'swarm', start('finder')))),
    call('g-1', 'graph', inNode('research', call('s-1', 'swarm', { type: 'multiagent_handoff', from_node_ids: ['finder'], to_node_ids: ['checker'], message: 'Ten.' }))),
    call('s-2', 'swarm', start('editor'), { task: 'Edit', agents: [{ name: 'editor', instructions: 'Edit.' }] }),
  ])
  assert.deepEqual(state.formation.nodes.map((node) => [node.id, node.kind]), [['g-1', 'graph'], ['s-2', 'swarm']])
  assert.deepEqual(state.formation.edges, [{ from: 'g-1', to: 's-2' }])
  const graph = state.formation.nodes[0]
  assert.deepEqual(graph?.children?.map((node) => [node.id, node.kind, node.skill, node.design?.makes, node.design?.system_prompt, node.design?.tools]), [
    ['research', 'agent', undefined, '', 'You run the research desk.', ['swarm']],
    ['write', 'agent', undefined, 'report', 'You write.', ['web_search']],
    ['read', 'agent', 'pdf', '', 'You read.', []],
    ['s-1', 'swarm', undefined, undefined, undefined, undefined],
  ])
  assert.deepEqual(graph?.edges, [{ from: 'research', to: 'write' }, { from: 'research', to: 's-1' }])
  const desk = graph?.children?.[3]
  assert.deepEqual(desk?.children?.map((node) => node.id), ['finder', 'checker'])
  assert.deepEqual(desk?.edges, [{ from: 'finder', to: 'checker' }])
  assert.equal(state.nodes['g-1/s-1/finder']?.status, 'executing')
  assert.equal(state.nodes['lead'], undefined)
})

test('a workflow stands as one, and a step of a graph that is a team holds it, however deep', () => {
  const call = (id: string, name: string, data: Record<string, unknown>, input?: Record<string, unknown>) => ({
    tool_stream_event: { tool_use: { toolUseId: id, name, ...(input ? { input } : {}) }, data },
  })
  const start = (node: string, node_type = 'agent') => ({ type: 'multiagent_node_start', node_id: node, node_type })
  const inNode = (node: string, event: Record<string, unknown>) => ({ type: 'multiagent_node_stream', node_id: node, event })
  const state = run([
    call('w-1', 'workflow', start('plan'), { task: 'Plan it', nodes: [{ name: 'plan', instructions: 'Plan.' }, { name: 'book', instructions: 'Book.' }], edges: [{ from_node: 'plan', to_node: 'book' }] }),
    call('g-1', 'graph', start('research', 'graph'), {
      task: 'Write it',
      nodes: [{ name: 'research', formation: 'desk' }, { name: 'review', instructions: 'Review.' }],
      edges: [{ from_node: 'research', to_node: 'review' }, { from_node: 'review', to_node: 'research', when_result_contains: 'revision needed' }],
      entry_points: ['research'], max_node_executions: 6,
      formations: [
        { name: 'desk', kind: 'graph', nodes: [{ name: 'find', instructions: 'Find.' }, { name: 'debate', formation: 'panel' }], edges: [{ from_node: 'find', to_node: 'debate' }] },
        { name: 'panel', kind: 'swarm', nodes: [{ name: 'for', instructions: 'For.' }, { name: 'against', instructions: 'Against.' }] },
      ],
    }),
    call('g-1', 'graph', inNode('research', inNode('debate', start('for')))),
    call('g-1', 'graph', inNode('research', inNode('debate', { type: 'multiagent_handoff', from_node_ids: ['for'], to_node_ids: ['against'], message: 'Your turn.' }))),
  ])
  assert.deepEqual(state.formation.nodes.map((node) => [node.id, node.kind, node.label]), [['w-1', 'workflow', 'Workflow'], ['g-1', 'graph', 'Graph']])
  assert.deepEqual(state.formation.nodes[0]?.children?.map((node) => node.id), ['plan', 'book'])
  const graph = state.formation.nodes[1]
  assert.deepEqual(graph?.children?.map((node) => [node.id, node.kind]), [['research', 'graph'], ['review', 'agent']])
  assert.deepEqual(graph?.edges, [{ from: 'research', to: 'review' }, { from: 'review', to: 'research', when: 'revision needed' }])
  const debate = graph?.children?.[0]?.children?.[1]
  assert.deepEqual([debate?.kind, debate?.children?.map((node) => node.id), debate?.edges], ['swarm', ['for', 'against'], [{ from: 'for', to: 'against' }]])
  assert.equal(state.nodes['g-1/research/debate/for']?.status, 'executing')
})

test('a risky call an agent waits on is open until it is answered', () => {
  const asked = run([
    { type: 'approval_asked', id: 'a-1', prompt: 'Approve "send_email"?' },
    { type: 'approval_asked', id: 'a-2', prompt: 'Approve "buy_domain"?' },
  ])
  assert.deepEqual(asked.approvals, [{ id: 'a-1', prompt: 'Approve "send_email"?' }, { id: 'a-2', prompt: 'Approve "buy_domain"?' }])
  assert.deepEqual(run([{ type: 'approval_closed', id: 'a-1' }], asked).approvals?.map((item) => item.id), ['a-2'])
})
