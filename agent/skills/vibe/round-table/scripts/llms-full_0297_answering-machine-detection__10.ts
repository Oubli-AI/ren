const detector = new voice.AMD(session, { openingText: 'Hi, this is Alex from Acme Dental.' });
await detector.start();
try {
  // Create the SIP participant here.
  const result = await detector.execute();
} finally {
  await detector.aclose();
}

