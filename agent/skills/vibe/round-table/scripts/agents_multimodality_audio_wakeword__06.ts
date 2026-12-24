import { WakeWordListener, WakeWordModel } from '@livekit/wakeword';

const model = await WakeWordModel.create(['/models/hey_livekit.onnx']);
const listener = new WakeWordListener(model, { threshold: 0.5, debounce: 2 });

const button = document.querySelector('button');
if (button) {
  button.onclick = async () => {
    await listener.start();
    for await (const detection of listener.detections()) {
      console.log(`Detected ${detection.name} (${detection.confidence})`);
      // Connect to your agent and await the end of the session here.
    }
  };
}

