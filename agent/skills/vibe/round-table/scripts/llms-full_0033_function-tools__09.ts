const myTool = llm.tool({
  name: 'myTool',
  description: 'Example tool that hands off to another agent',
  execute: async (_, { ctx }) => {
    return llm.handoff({
      agent: createSomeAgent(),
      returns: 'Transferring the user to SomeAgent',
    });
  },
});

