const session = new voice.AgentSession({
   llm: new google.beta.realtime.RealtimeModel({
      model: "gemini-3.8-live",
      vertexai: true,
      project: "my-project",
      location: "eu",
   }),
});

