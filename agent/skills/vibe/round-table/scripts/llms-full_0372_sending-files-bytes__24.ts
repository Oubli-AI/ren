room.registerByteStreamHandler('my-topic', async (reader, participantInfo) => {
  const info = reader.info;

  // A reader can only be consumed once. Collect the chunks as they arrive, as
  // here, or call `reader.readAll()` to get the whole payload in a single call.
  const chunks: Uint8Array[] = [];
  try {
    for await (const chunk of reader) {
      chunks.push(chunk);
    }
  } catch (error) {
    // A read can fail partway through, for example if the sender aborts the
    // stream or this client fully reconnects.
    console.error(`Byte stream ${info.streamId} failed:`, error);
    return;
  }

  const file = new Blob(chunks, { type: info.mimeType });

  console.log(
    `File "${info.name}" received from ${participantInfo.identity}\n` +
    `  Topic: ${info.topic}\n` +
    `  Timestamp: ${info.timestamp}\n` +
    `  ID: ${info.streamId}\n` +
    `  Size: ${file.size}` // Assembled size; `info.totalSize` is the sender's declared size, if known
  );
});

