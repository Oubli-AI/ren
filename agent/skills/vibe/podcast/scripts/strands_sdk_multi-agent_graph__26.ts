const needsRevision: EdgeHandler = (state) => {
  const resultText = state
    .node('reviewer')!
    .content.map((b) => ('text' in b ? b.text : ''))
    .join('')
  return resultText.toLowerCase().includes('revision needed')
}

const isApproved: EdgeHandler = (state) => {
  const resultText = state
    .node('reviewer')!
    .content.map((b) => ('text' in b ? b.text : ''))
    .join('')
  return resultText.toLowerCase().includes('approved')
}

const graph = new Graph({
  nodes: [draftWriter, reviewer, publisher],
  edges: [
    ['draft_writer', 'reviewer'],
    { source: 'reviewer', target: 'draft_writer', handler: needsRevision },
    { source: 'reviewer', target: 'publisher', handler: isApproved },
  ],
  // The loop gives draft_writer an incoming edge, so set the source explicitly
  sources: ['draft_writer'],
  // Set execution limits to prevent infinite loops
  maxSteps: 10,
})
