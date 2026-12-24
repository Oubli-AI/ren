room.registerTextStreamHandler('my-topic', async (reader, participantInfo) => {
  const info = reader.info;
  console.log(
    `Received text stream from ${participantInfo.identity}\n` +
    `  Topic: ${info.topic}\n` +
    `  Timestamp: ${info.timestamp}\n` +
    `  ID: ${info.streamId}\n` +
    `  Size: ${info.totalSize}` // Optional, only available if the stream was sent with `sendText`
  );

  // A reader can only be consumed once. Process the chunks as they arrive, as
  // here, or call `reader.readAll()` to get the whole message in a single call.
  try {
    for await (const chunk of reader) {
      console.log(`Next chunk: ${chunk}`);
    }
  } catch (error) {
    // A read can fail partway through, for example if the sender aborts the
    // stream or this client fully reconnects.
    console.error(`Text stream ${info.streamId} failed:`, error);
  }
});

