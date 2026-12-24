const handle = session.say('Hello world', { allowInterruptions: false });

try {
  handle.interrupt();
} catch {
  handle.interrupt(true);
}

