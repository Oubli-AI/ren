const { DeepgramClient } = require('@deepgram/sdk');

// Reads DEEPGRAM_API_KEY from the environment.
const deepgram = new DeepgramClient({ apiKey: process.env.DEEPGRAM_API_KEY });

const connection = await deepgram.speak.v2.createConnection({ model: 'flux-haley-en' });

// Audio arrives as binary frames; control messages (SpeechStarted,
// SpeechMetadata, ...) arrive as JSON.
connection.on('message', handleMessage);
connection.on('error', console.error);

connection.connect();

// Stream LLM tokens into the active turn as they arrive.
for (const token of llmTokens) {
  connection.sendSpeak({ type: 'Speak', text: token });
}

// Flush ends the turn: the server generates the remaining audio
// and emits SpeechMetadata.
connection.sendFlush({ type: 'Flush' });
connection.sendClose({ type: 'Close' });
