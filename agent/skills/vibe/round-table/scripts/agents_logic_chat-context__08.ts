// Copy everything
const fullCopy = ctx.agent.chatCtx.copy();

// Copy only user/assistant turns, without tool calls
const turnsOnly = ctx.agent.chatCtx.copy({ excludeInstructions: true, excludeFunctionCall: true });

