const detector = new voice.AMD(session, { gateReplies: false });
await detector.start();
let result: voice.AMDCompletedEvent;
try {
  // Create the SIP participant here.
  result = await detector.execute();
} finally {
  await detector.aclose();
}

if (
  result.category !== voice.AMDCategory.HUMAN &&
  result.category !== voice.AMDCategory.UNCERTAIN
) {
  await session.interrupt({ force: true }).await;
  ctx.shutdown(result.category);
}

