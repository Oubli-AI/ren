room.registerByteStreamHandler('agent-images', async (reader, participantInfo) => {
  let data: Uint8Array[];
  try {
    data = await reader.readAll();
  } catch (error) {
    // A read can fail partway through, for example if the sender aborts the
    // stream or this client fully reconnects.
    console.error('Failed to receive image:', error);
    return;
  }

  const blob = new Blob(data, { type: reader.info.mimeType });
  const url = URL.createObjectURL(blob);

  // Display the image in your UI
  const img = document.createElement('img');
  img.src = url;
  document.body.appendChild(img);
});

