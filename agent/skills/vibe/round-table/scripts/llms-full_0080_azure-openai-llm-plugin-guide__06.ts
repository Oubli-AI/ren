import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: openai.LLM.withAzure({
        azureDeployment: "<model-deployment>",
        azureEndpoint: "https://<endpoint>.openai.azure.com/",  // or AZURE_OPENAI_ENDPOINT
        apiKey: "<api-key>",  // or AZURE_OPENAI_API_KEY
        apiVersion: "2024-10-01-preview",  // or OPENAI_API_VERSION
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

