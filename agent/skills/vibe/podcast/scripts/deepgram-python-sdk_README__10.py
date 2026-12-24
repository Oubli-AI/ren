from deepgram import DeepgramClient
from deepgram.environment import DeepgramClientEnvironment

client = DeepgramClient(
    environment=DeepgramClientEnvironment(
        base="http://127.0.0.1:8000",
        production="ws://127.0.0.1:8000",
        agent="ws://127.0.0.1:8000",
        agent_rest="http://127.0.0.1:8000",
    ),
    auth=False,
)
