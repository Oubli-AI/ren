const stream = track.subscribe();

for await (const frame of stream) {
  console.log('Received frame:', frame.payload);
}

