function createAssistant() {
  const tasks: Set<Task<void>> = new Set(); // Prevent garbage collection of running tasks
  const agent = voice.Agent.create({
    instructions: 'You are a helpful voice AI assistant.',
    onEnter() {
      // Register byte stream handler for receiving images
      getJobContext().room.registerByteStreamHandler('images', async (stream: ByteStreamReader) => {
        const task = Task.from((controller) => imageReceived(stream, controller));
        tasks.add(task);

        task.result
          .catch((error) => {
            // Catches anything the task throws, including a failed read (the sender
            // aborts, or the agent fully reconnects mid-transfer). Without this the
            // rejection would go unhandled in the agent process.
            console.error('Failed to handle image:', error);
          })
          .finally(() => {
            tasks.delete(task);
          });
      });
    },
  });

  async function imageReceived(
    stream: ByteStreamReader,
    controller: AbortController,
  ): Promise<void> {
    const chunks: Uint8Array[] = [];

    // Read all chunks from the stream
    for await (const chunk of stream) {
      if (controller.signal.aborted) return;
      chunks.push(chunk);
    }

    // Combine all chunks into a single buffer
    const totalLength = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
    const imageBytes = new Uint8Array(totalLength);
    let offset = 0;

    for (const chunk of chunks) {
      imageBytes.set(chunk, offset);
      offset += chunk.length;
    }

    const chatCtx = agent.chatCtx.copy();

    // Encode the image to base64 and add it to the chat context
    const imageContent = llm.createImageContent({
      image: `data:image/png;base64,${Buffer.from(imageBytes).toString('base64')}`,
      inferenceDetail: 'auto',
    });

    chatCtx.addMessage({
      role: 'user',
      content: [imageContent],
    });

    if (controller.signal.aborted) return;
    await agent.updateChatCtx(chatCtx);
  }

  return agent;
}

