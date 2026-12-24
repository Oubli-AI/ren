async transcriptionNode(
  text: ReadableStream<string | TimedString>,
  modelSettings: ModelSettings,
): Promise<ReadableStream<string | TimedString> | null> {
  return new ReadableStream({
    async start(controller) {
      const reader = text.getReader();
      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          if (typeof value === 'object' && 'startTime' in value) {
            console.log(`TimedString: '${value.text}' (${value.startTime} - ${value.endTime})`);
          }
          controller.enqueue(value);
        }
        controller.close();
      } finally {
        reader.releaseLock();
      }
    },
  });
}

