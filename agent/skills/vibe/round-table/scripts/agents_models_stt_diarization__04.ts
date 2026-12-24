import { voice } from '@livekit/agents';

session.on(voice.AgentSessionEventTypes.UserInputTranscribed, (event) => {
    if (event.isFinal) {
        console.log(`[${event.speakerId}] ${event.transcript}`);
    }
});

