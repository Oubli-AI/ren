use hound::{WavSpec, WavWriter, SampleFormat};

let mut stream = NativeAudioStream::new(track.rtc_track(), SAMPLE_RATE, NUM_CHANNELS);
let spec = WavSpec {
    channels: NUM_CHANNELS as u16,
    sample_rate: SAMPLE_RATE as u32,
    bits_per_sample: 16,
    sample_format: SampleFormat::Int,
};
let mut writer = WavWriter::create("output.wav", spec)?;

while let Some(frame) = stream.next().await {
    for sample in frame.data.iter() {
        writer.write_sample(*sample)?;
    }
}
writer.finalize()?;

