async function processChunksSequential(chunks, ttsFunction) {
  const results = [];
  for (let i = 0; i < chunks.length; i++) {
    const chunk = chunks[i];
    // You might prioritize the first chunk for faster response
    const result = await ttsFunction(chunk);
    results.push(result);
  }
  return results;
}
