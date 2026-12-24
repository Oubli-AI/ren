# For more Python SDK migration guides, visit:
# https://github.com/deepgram/deepgram-python-sdk/tree/main/docs

async def process_chunks_sequential(chunks, tts_function):
    results = []
    for i, chunk in enumerate(chunks):
        # You might prioritize the first chunk for faster response
        result = await tts_function(chunk)
        results.append(result)
    return results
