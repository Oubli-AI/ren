import { WakeWordModel } from '@livekit/wakeword';

const model = await WakeWordModel.create(['hey_livekit.onnx'], { sampleRate: 48000 });
const scores = await model.predict(audioFrame);
if (scores.hey_livekit >= 0.5) {
  console.log('Wakeword detected!');
}

