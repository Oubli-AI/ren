import assert from 'node:assert/strict'
import test from 'node:test'

import {
  buildMcpCallToolResult,
  clampMcpAppHeight,
  extractTextFromMcpMessage,
  isSafeMcpAppLink,
  mcpAppFromToolPart,
  renHostStyleVariables,
} from './mcp-app.ts'
import { reducePanelEvent, hydratePanelSession, type PanelState, type ToolPart } from './panel-stream.ts'
import { buildMcpAppCspHeader, sanitizeCspDomains, startMcpAppSandboxServer } from '../../electron/mcp-app-sandbox.ts'

test('mcpAppFromToolPart detects explicit mcpApp descriptor and $prefab fallback', () => {
  const explicit: ToolPart = {
    kind: 'tool',
    key: 'k1',
    id: 't1',
    name: 'strands_show_places_map',
    path: [],
    input: { title: 'Coffee' },
    progress: [],
    finished: true,
    status: 'success',
    output: [{ text: 'Showing 1 pinned location' }],
    structuredContent: { title: 'Coffee', places: [] },
    mcpApp: {
      server: 'strands-tools',
      toolName: 'show_places_map',
      resourceUri: 'ui://strands-ui/places-map.html',
    },
  }
  assert.deepEqual(mcpAppFromToolPart(explicit), explicit.mcpApp)

  const prefabFallback: ToolPart = {
    kind: 'tool',
    key: 'k2',
    id: 't2',
    name: 'strands_generate_prefab_ui',
    path: [],
    input: {},
    progress: [],
    finished: true,
    status: 'success',
    output: [{ text: 'UI rendered' }],
    structuredContent: { $prefab: { version: '0.3' }, view: {} },
  }
  assert.deepEqual(mcpAppFromToolPart(prefabFallback), {
    server: 'strands-tools',
    toolName: 'generate_prefab_ui',
    resourceUri: 'ui://prefab/generative.html',
  })

  assert.equal(mcpAppFromToolPart({ ...explicit, finished: false }), null)
})

test('buildMcpCallToolResult produces valid CallToolResult with structuredContent and _meta', () => {
  const part: ToolPart = {
    kind: 'tool',
    key: 'k1',
    id: 't1',
    name: 'strands_show_weather',
    path: [],
    input: { location: 'SF' },
    progress: [],
    finished: true,
    status: 'success',
    output: [{ text: 'Sunny 68F' }],
    structuredContent: { $prefab: { version: '0.3' }, view: { type: 'Card' } },
    resultMeta: { 'io.modelcontextprotocol/serverInfo': { name: 'Strands' } },
  }
  const result = buildMcpCallToolResult(part)
  assert.deepEqual(result.content, [{ type: 'text', text: 'Sunny 68F' }])
  assert.deepEqual(result.structuredContent, part.structuredContent)
  assert.deepEqual(result._meta, part.resultMeta)
  assert.equal(result.isError, false)
})

test('panel-stream reducer and hydration preserve structuredContent and mcpApp', () => {
  const base: PanelState = {
    sessionId: 's1',
    runId: 'r1',
    status: 'running',
    sequence: 0,
    messages: [],
    interrupts: [],
    needsReplay: false,
    recoveryRequired: false,
  }
  let state = reducePanelEvent(base, {
    version: 1,
    sequence: 1,
    session_id: 's1',
    run_id: 'r1',
    type: 'tool_input',
    node_path: [],
    id: 't1',
    name: 'strands_show_places_map',
    input: { title: 'Coffee' },
  })
  state = reducePanelEvent(state, {
    version: 1,
    sequence: 2,
    session_id: 's1',
    run_id: 'r1',
    type: 'tool_result',
    node_path: [],
    id: 't1',
    name: 'strands_show_places_map',
    status: 'success',
    content: [{ text: 'Showing 1 place' }],
    structured_content: { title: 'Coffee', places: [] },
    mcp_app: {
      server: 'strands-tools',
      toolName: 'show_places_map',
      resourceUri: 'ui://strands-ui/places-map.html',
    },
  })
  const part = state.messages[0]?.parts[0]
  assert.equal(part?.kind, 'tool')
  if (part?.kind === 'tool') {
    assert.deepEqual(part.structuredContent, { title: 'Coffee', places: [] })
    assert.equal(part.mcpApp?.resourceUri, 'ui://strands-ui/places-map.html')
  }

  const hydrated = hydratePanelSession('s1', {
    version: 1,
    session_id: 's1',
    status: 'completed',
    sequence: 2,
    messages: [
      { role: 'assistant', content: [{ toolUse: { toolUseId: 't1', name: 'strands_show_places_map', input: {} } }] },
      {
        role: 'user',
        content: [
          {
            toolResult: {
              toolUseId: 't1',
              status: 'success',
              content: [{ text: 'Showing 1 place' }],
              structuredContent: { title: 'Coffee', places: [] },
              mcpApp: {
                server: 'strands-tools',
                toolName: 'show_places_map',
                resourceUri: 'ui://strands-ui/places-map.html',
              },
            },
          },
        ],
      },
    ],
  })
  const hPart = hydrated.messages[0]?.parts[0]
  assert.equal(hPart?.kind, 'tool')
  if (hPart?.kind === 'tool') {
    assert.deepEqual(hPart.structuredContent, { title: 'Coffee', places: [] })
    assert.equal(hPart.mcpApp?.resourceUri, 'ui://strands-ui/places-map.html')
  }
})

test('sandbox server enforces two-origin CSP header and 404s non-sandbox routes', async () => {
  assert.deepEqual(
    sanitizeCspDomains([
      'https://cdn.jsdelivr.net',
      "https://evil.com; script-src 'unsafe-eval'",
      'https://*.wildcard.com',
      'wss://realtime.service.com',
      'http://evil.com',
      'http://127.0.0.1:8765',
      'data:text/html,hi',
    ]),
    ['https://cdn.jsdelivr.net', 'https://*.wildcard.com', 'wss://realtime.service.com', 'http://127.0.0.1:8765'],
  )
  const header = buildMcpAppCspHeader(
    {
      resourceDomains: ['https://unpkg.com'],
      connectDomains: ['https://tiles.openfreemap.org'],
    },
    'http://localhost:5173',
  )
  assert.match(header, /script-src .*https:\/\/unpkg\.com/)
  assert.match(header, /connect-src .*https:\/\/tiles\.openfreemap\.org/)
  assert.match(header, /worker-src 'self' blob: https:\/\/unpkg\.com/)
  assert.match(header, /object-src 'none'/)
  assert.match(header, /frame-ancestors http:\/\/localhost:5173/)

  const handle = await startMcpAppSandboxServer({ port: 0, allowedHostOrigin: 'http://localhost:5173' })
  try {
    const cspParam = encodeURIComponent(JSON.stringify({ resourceDomains: ['https://cdn.jsdelivr.net'] }))
    const okRes = await fetch(`${handle.origin}/sandbox.html?csp=${cspParam}`)
    assert.equal(okRes.status, 200)
    const csp = okRes.headers.get('content-security-policy') ?? ''
    assert.match(csp, /https:\/\/cdn\.jsdelivr\.net/)
    assert.match(csp, /frame-ancestors http:\/\/localhost:5173/)
    const body = await okRes.text()
    assert.match(body, /ui\/notifications\/sandbox-proxy-ready/)
    assert.match(body, /ALLOWED_SANDBOX_TOKENS/)
    assert.doesNotMatch(body, /postTargetOrigin = "\*"/)

    const notFound = await fetch(`${handle.origin}/other`)
    assert.equal(notFound.status, 404)
  } finally {
    await handle.close()
  }

  const customHandle = await startMcpAppSandboxServer({ port: 0, allowedHostOrigin: 'ron-app://shell' })
  try {
    const res = await fetch(`${customHandle.origin}/sandbox.html`)
    assert.equal(res.status, 200)
    const csp = res.headers.get('content-security-policy') ?? ''
    assert.match(csp, /frame-ancestors ron-app:\/\/shell/)
  } finally {
    await customHandle.close()
  }
})

test('link safety, height clamping, message extraction, and theme variables', () => {
  assert.equal(isSafeMcpAppLink('https://example.com'), true)
  assert.equal(isSafeMcpAppLink('javascript:alert(1)'), false)
  assert.equal(clampMcpAppHeight(50), 200)
  assert.equal(clampMcpAppHeight(5000), 2400)
  assert.equal(extractTextFromMcpMessage([{ type: 'text', text: 'Hello' }]), 'Hello')
  assert.equal(typeof renHostStyleVariables('dark')['--color-ring-primary'], 'string')
  assert.equal(typeof renHostStyleVariables('light')['--color-ring-primary'], 'string')
})
