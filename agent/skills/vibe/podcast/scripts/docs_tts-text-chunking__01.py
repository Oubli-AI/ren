# For more Python SDK migration guides, visit:
# https://github.com/deepgram/deepgram-python-sdk/tree/main/docs

import re

def chunk_by_sentence(text):
    # Split text at sentence boundaries (periods, question marks, exclamation points)
    # while preserving the punctuation
    sentences = re.split(r'(?<=[.!?])\s+', text)

    # Remove any empty chunks
    return [sentence for sentence in sentences if sentence]

# Example usage
text = "Hello, welcome to Deepgram. This is an example of text chunking. How does it sound?"
chunks = chunk_by_sentence(text)

for i, chunk in enumerate(chunks):
    print(f"Chunk {i+1}: {chunk}")

# Output:
# Chunk 1: Hello, welcome to Deepgram.
# Chunk 2: This is an example of text chunking.
# Chunk 3: How does it sound?
