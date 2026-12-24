// Assuming `track` is a `RemoteDataTrack`:

useEffect(() => {
  const controller = new AbortController();
  const stream = track.subscribe({ signal: controller.signal });

  (async () => {
    for await (const frame of stream) {
      console.log('Received frame:', frame.payload);
    }
  })();

  return () => {
    controller.abort();
  };
}, [track]);

