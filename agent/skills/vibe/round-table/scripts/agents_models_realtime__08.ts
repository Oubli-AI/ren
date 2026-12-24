const session = new voice.AgentSession({
   llm: new openai.realtime.RealtimeModel({ modalities: ["text"] }), // Or other realtime model plugin
   tts: "fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a" // Or other TTS instance of your choice
});

