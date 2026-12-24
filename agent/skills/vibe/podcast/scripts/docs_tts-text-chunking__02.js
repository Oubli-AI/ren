function chunkBySentence(text) {
  // Split text at sentence boundaries (periods, question marks, exclamation points)
  // while preserving the punctuation
  const sentences = text.split(/(?<=[.!?])\s+/);

  // Remove any empty chunks
  return sentences.filter(sentence => sentence);
}

// Example usage
const text = "Hello, welcome to Deepgram. This is an example of text chunking. How does it sound?";
const chunks = chunkBySentence(text);

chunks.forEach((chunk, index) => {
  console.log(`Chunk ${index + 1}: ${chunk}`);
});

// Output:
// Chunk 1: Hello, welcome to Deepgram.
// Chunk 2: This is an example of text chunking.
// Chunk 3: How does it sound?
