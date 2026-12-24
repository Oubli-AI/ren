const detector = new voice.AMD(session, { voicemailInstructions: null });
await detector.start();
try {
  // Create the SIP participant here.
  const result = await detector.execute();
  if (result.category === voice.AMDCategory.MACHINE_VM) {
    ctx.shutdown('voicemail');
  }
} finally {
  await detector.aclose();
}

