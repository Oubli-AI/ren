import { workflows } from '@livekit/agents';

class ExistingProfileFound extends Error {}

const taskGroup = new workflows.TaskGroup({
  chatCtx: ctx.agent.chatCtx.copy(),
  onTaskCompleted: async ({ taskId, result }) => {
    if (taskId === 'get_email_task') {
      const { email } = result as { email: string };
      if (database.findUserByEmail(email)) {
        throw new ExistingProfileFound();
      }
    }
  },
});

taskGroup.add(() => createGetEmailTask(), {
  id: 'get_email_task',
  description: "Collects the user's email",
});
taskGroup.add(() => createGetAddressTask(), {
  id: 'get_address_task',
  description: "Collects the user's address",
});

try {
  const results = await taskGroup.run();
} catch (e) {
  if (e instanceof ExistingProfileFound) {
    // Safe to run cleanup logic here — the task group is no longer iterating
    await ctx.session.generateReply({ instructions: 'Welcome the returning user.' });
  } else {
    throw e;
  }
}

