import { voice } from '@livekit/agents';

session.on(voice.AgentSessionEventTypes.Error, (ev) => {
  if (ev.error.recoverable) {
    return;
  }

  logger.error(`Unrecoverable error: ${ev.error}`);

  session.say(
    "I'm having trouble connecting right now. Please try again shortly.",
    { allowInterruptions: false },
  );
});

