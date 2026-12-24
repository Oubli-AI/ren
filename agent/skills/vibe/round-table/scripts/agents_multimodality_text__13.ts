import { voice } from '@livekit/agents';

const redactEmails = (text: ReadableStream<string>): ReadableStream<string> => {
  return new ReadableStream({
    async start(controller) {
      const reader = text.getReader();
      let buffer = '';
      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += value;
          // flush everything before the last potential partial email
          const lastSpace = buffer.lastIndexOf(' ');
          if (lastSpace !== -1) {
            const safe = buffer.slice(0, lastSpace + 1);
            controller.enqueue(safe.replace(/\S+@\S+\.\S+/g, 'email redacted'));
            buffer = buffer.slice(lastSpace + 1);
          }
        }
        if (buffer) {
          controller.enqueue(buffer.replace(/\S+@\S+\.\S+/g, 'email redacted'));
        }
        controller.close();
      } finally {
        reader.releaseLock();
      }
    },
  });
};

const session = new voice.AgentSession({
  stt: 'assemblyai/assemblyai-stt-3-7-realtime-agent',
  llm: 'google/gemma-4-31b-it',
  tts: 'fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a',
  ttsTextTransforms: [
    'filter_markdown',
    redactEmails,
    voice.textTransforms.replace({ 'ACME': 'Acme Corp' }),
  ],
});

