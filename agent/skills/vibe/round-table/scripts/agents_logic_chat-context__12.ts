primaryCtx.merge(otherCtx);

// Merge without carrying over tool calls
primaryCtx.merge(otherCtx, { excludeFunctionCall: true });

