let mut stream = NativeAudioStream::new(track.rtc_track(), SAMPLE_RATE, NUM_CHANNELS);
while let Some(frame) = stream.next().await {
    // ... do something with frame.data ...
}

