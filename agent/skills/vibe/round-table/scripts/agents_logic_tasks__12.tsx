import { workflows, llm } from '@livekit/agents';

// Create and configure TaskGroup with the current agent's chat context
const chatCtx = ctx.agent.chatCtx.copy();
const taskGroup = new workflows.TaskGroup({ chatCtx });

// Add tasks using arrow-function factories
taskGroup.add(() => createGetEmailTask(), {
  id: 'get_email_task',
  description: "Collects the user's email",
});
taskGroup.add(() => createGetCommuteTask(), {
  id: 'get_commute_task',
  description: "Records the user's commute flexibility",
});

// Execute the task group
const results = await taskGroup.run(); // Returns TaskGroupResult object
const taskResults = results.taskResults;

// Access results by task ID
console.log(taskResults);
// Output: {
//   get_email_task: { email: "john.doe@gmail.com" },
//   get_commute_task: { canCommute: true, commuteMethod: "subway" }
// }

