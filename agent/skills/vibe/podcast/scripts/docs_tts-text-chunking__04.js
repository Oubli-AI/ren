const fs = require("fs");
const { Readable } = require("stream");
const { pipeline } = require("stream/promises");

class SimpleTextChunker {
  constructor(deepgram) {
    this.queue = []; // Queue to store incoming paragraph chunks
    this.deepgram = deepgram;
    this.chunkNumber = 0;
    this.pendingText = "";
  }

  async synthesizeAndSave(text) {
    const audioResponse = await this.deepgram.speak.v1.audio.generate({
      text,
      model: "aura-2-thalia-en",
    });

    this.chunkNumber += 1;
    const filename = `chunk-${this.chunkNumber}.mp3`;
    await pipeline(
      Readable.fromWeb(audioResponse.stream()),
      fs.createWriteStream(filename)
    );
    console.log(`Audio saved to ${filename}`);
  }

  async processTextStream(paragraph) {
    // Queue paragraph as it arrives
    this.queue.push(paragraph);
    console.log(`Received and queued paragraph: ${paragraph}`);

    // Process the queue
    while (this.queue.length > 0) {
      // Get the next paragraph from the queue
      const paragraph = this.queue.shift();

      this.pendingText += paragraph;
      const matches = [...this.pendingText.matchAll(/[^.!?]+[.!?]/g)];
      if (matches.length === 0) continue;

      const lastMatch = matches[matches.length - 1];
      this.pendingText = this.pendingText
        .slice(lastMatch.index + lastMatch[0].length)
        .trimStart();

      // Process each sentence sequentially
      for (const match of matches) {
        const sentence = match[0].trim();
        // Send the sentence to TTS
        console.log(`Sending sentence to TTS: ${sentence}`);

        try {
          await this.synthesizeAndSave(sentence);
        } catch (error) {
          console.error('Error generating speech:', error);
        }
      }
    }
  }

  async flush() {
    if (this.pendingText.trim()) {
      await this.synthesizeAndSave(this.pendingText.trim());
      this.pendingText = "";
    }
  }
}

// Example usage with an array of paragraph chunks
async function main() {
  const { DeepgramClient } = require('@deepgram/sdk');

  // This simulates text coming in as paragraph chunks from an LLM
  const paragraphChunks = [
    "Hello",
    " world. Deepgram's TTS API offers low latency.",
    "It works great for voice agents.",
    "This approach simulates receiving chunks as paragraphs. Each paragraph may contain one or two sentences.",
    "Try it today! You'll be impressed with the results."
  ];

  const deepgram = new DeepgramClient({ apiKey: process.env.DEEPGRAM_API_KEY });
  const chunker = new SimpleTextChunker(deepgram);

  // Process each paragraph sequentially
  for (const paragraph of paragraphChunks) {
    await chunker.processTextStream(paragraph);
  }
  await chunker.flush();
}

// Run the example
main().catch(console.error);
