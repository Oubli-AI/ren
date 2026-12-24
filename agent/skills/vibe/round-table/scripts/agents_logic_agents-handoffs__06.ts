await session.start({
  agent: createCustomerServiceAgent(),
  room: ctx.room,
});

