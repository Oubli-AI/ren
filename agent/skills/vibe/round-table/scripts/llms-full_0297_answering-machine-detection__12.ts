const detector = new voice.AMD(session, { participantIdentity });

detector.on('amd_prediction', (event) => {
  logger.info({ category: event.category, stage: event.stage }, 'amd prediction');
});

await detector.start();
try {
  // ...
} finally {
  await detector.aclose();
}

