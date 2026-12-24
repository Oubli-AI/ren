# For more Python SDK migration guides, visit:
# https://github.com/deepgram/deepgram-python-sdk/tree/main/docs

import os
import logging

from deepgram import (
    DeepgramClient,
)

def main():
    try:
        # STEP 1 Create a Deepgram client using the API key from environment variables
        deepgram = DeepgramClient()

        # STEP 2 Call the generate method on the speak property
        response = deepgram.speak.v1.audio.generate(
            text="Hello world!",
            model="aura-2-thalia-en"
        )

        # Save the audio file
        with open("test.mp3", "wb") as audio_file:
            for chunk in response:
                audio_file.write(chunk)

        print(f"Audio saved to test.mp3")

    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    main()
