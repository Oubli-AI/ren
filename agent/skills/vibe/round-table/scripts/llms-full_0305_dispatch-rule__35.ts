export default {
  async entry(ctx: JobContext) {
    // The room name matches the unique ID set in the SIP `To` header
    const callId = ctx.room.name;

    // Define a function named loadCallContext that loads
    // per-call context that your application controls
    const context = await loadCallContext(callId);
  },
};

