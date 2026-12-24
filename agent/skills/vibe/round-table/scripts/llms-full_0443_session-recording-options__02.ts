// Follow the project setting (default)
await session.start({ agent });

// Record everything the project setting allows
await session.start({ agent, record: true });

// Record nothing
await session.start({ agent, record: false });

// Record audio only
await session.start({
  agent,
  record: { audio: true, traces: false, logs: false, transcript: false },
});

// Redact this session even if the project setting is off
await session.start({ agent, record: { redaction: true } });

