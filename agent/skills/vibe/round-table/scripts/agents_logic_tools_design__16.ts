const verifyUser = llm.tool({
  name: 'verifyUser',
  description: 'Verify the user so they can manage their account.',
  parameters: z.object({ email: z.string() }),
  execute: async ({ email }, { ctx }) => {
    const user = await usersApi.lookup(email);
    if (!user) return 'No account found with that email.';

    const agent = ctx.session.currentAgent;
    await agent.updateTools([
      ...agent.toolCtx.tools,
      lookupMyReservations,
      cancelMyReservation,
    ]);
    await agent.updateInstructions(
      `${agent.instructions} The user is verified as ${user.name}.`,
    );
    return `Got it, ${user.name}. How can I help with your account?`;
  },
});

