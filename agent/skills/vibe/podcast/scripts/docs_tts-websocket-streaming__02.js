const { DeepgramClient } = require('@deepgram/sdk');
const { Speaker } = require('speaker');

// Configure speaker for linear16 audio playback
const speaker = new Speaker({
  channels: 1,
  bitDepth: 16,
  sampleRate: 48000,
  signed: true
});

// Create Deepgram client using API key from environment variable
const deepgram = new DeepgramClient({ apiKey: process.env.DEEPGRAM_API_KEY });

// Text to convert to speech
const TTS_TEXT = "Hello, this is a text to speech example using Deepgram.";

async function main() {
  try {
    // Create a WebSocket connection to Deepgram TTS
    const dgConnection = await deepgram.speak.v1.connect({
      model: "aura-2-thalia-en",
      encoding: "linear16",
      sample_rate: 48000
    });

    // Set up event handlers
    dgConnection.on('open', () => {
      console.log('Connection opened');

      // Send text to be converted to speech
      dgConnection.sendText({ type: "Text", text: TTS_TEXT });
    });

    // Handle messages (audio data and events)
    dgConnection.on('message', (data) => {
      if (typeof data === 'string') {
        console.log('Received audio chunk');
        // Play audio directly to speaker
        speaker.write(Buffer.from(data, 'base64'));
      }
    });

    // Handle connection close
    dgConnection.on('close', () => {
      console.log('Connection closed');
    });

    // Handle errors
    dgConnection.on('error', (error) => {
      console.error('WebSocket error:', error);
    });

    dgConnection.connect();
    await dgConnection.waitForOpen();

    // Clean up after 5 seconds
    setTimeout(() => {
      console.log('Closing connection...');
      dgConnection.sendClose({ type: "Close" });
      console.log('TTS stream completed');
    }, 5000);

  } catch (error) {
    console.error('An error occurred:', error);
  }
}

main();
