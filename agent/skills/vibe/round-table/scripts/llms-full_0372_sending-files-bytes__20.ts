room.registerByteStreamHandler('my-topic', async (reader, participantInfo) => {
  const info = reader.info;

  // Optional, allows you to display progress information if the stream was sent with `sendFile`
  reader.onProgress = (progress) => {
    console.log(`"progress ${progress ? (progress * 100).toFixed(0) : 'undefined'}%`);
  };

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
    console.error(`Byte stream ${info.id} failed:`, error);
    return;
  }

  const file = new Blob(chunks, { type: info.mimeType });

  console.log(
    `File "${info.name}" received from ${participantInfo.identity}\n` +
    `  Topic: ${info.topic}\n` +
    `  Timestamp: ${info.timestamp}\n` +
    `  ID: ${info.id}\n` +
    `  Size: ${file.size}` // Assembled size; `info.size` is the sender's declared size, if known
  );
});

