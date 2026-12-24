from google import genai
from google.genai import types
from livekit.plugins import google

# Load the large static context you want to reuse across requests.
with open("knowledge_base.md") as f:
    knowledge_base = f.read()

# Create the cache once.
# The create() method returns a CachedContent object. Pass its server-assigned `name`
# (such as "cachedContents/abc123") to the plugin.
client = genai.Client()
cache = client.caches.create(
    model="gemini-3.5-flash",
    config=types.CreateCachedContentConfig(
        system_instruction="You are a support agent. Answer using the knowledge base.",
        contents=[knowledge_base],
        ttl="3600s",  # cache expires one hour after creation
    ),
)

session = AgentSession(
    llm=google.LLM(model="gemini-3.5-flash", cached_content=cache.name),
    # ... tts, stt, vad, turn_handling, etc.
)

