from livekit.plugins import azure

session = AgentSession(
    llm=azure.responses.LLM(
        model="gpt-4o",
        azure_deployment="<model-deployment>",
        azure_endpoint="https://<endpoint>.openai.azure.com/",  # or AZURE_OPENAI_ENDPOINT
        api_version="2024-10-01-preview",  # or OPENAI_API_VERSION
    ),
    # ... tts, stt, vad, turn_detection, etc.
)

