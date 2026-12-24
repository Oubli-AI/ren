room.registerTextStreamHandler('lk.transcription', async (reader, participantInfo) => {
  let message: string;
  try {
    message = await reader.readAll();
  } catch (error) {
    // A read can fail partway through, for example if the sender aborts the
    // stream or this client fully reconnects.
    console.error('Failed to read transcription stream:', error);
    return;
  }

  if (reader.info.attributes?.['lk.transcribed_track_id']) {
    console.log(`New transcription from ${participantInfo.identity}: ${message}`);
  } else {
    console.log(`New message from ${participantInfo.identity}: ${message}`);
  }
});

