return llm.handoff({
  agent: createNextAgent(
    ctx.session.currentAgent.chatCtx.copy({ excludeInstructions: true }),
  ),
});

