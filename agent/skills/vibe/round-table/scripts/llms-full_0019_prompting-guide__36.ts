// Copy the current chat context to modify for this reply
const ctx = session.currentAgent.chatCtx.copy();
// Modify context as needed: replace instructions, trim history, inject context, etc.
// Then pass the modified context to generateReply without instructions
await session.generateReply({ chatCtx: ctx });

