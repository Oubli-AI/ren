use livekit_wakeword::WakeWordModel;

let mut model = WakeWordModel::new(&["hey_livekit.onnx"], 48000)?;
let scores = model.predict(&audio_chunk)?;
if scores["hey_livekit"] >= 0.5 {
    println!("Wakeword detected!");
    model.reset()?;
}

