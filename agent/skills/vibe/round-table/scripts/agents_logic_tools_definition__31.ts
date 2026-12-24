// Tool changes are tracked automatically
await agent.updateTools([newToolA, newToolB]);

// Instruction changes are also tracked
await agent.updateInstructions('You are now a support agent.');

