import { voice } from '@livekit/agents';

// Mock a tool error
{
  using _mock = voice.testing.withMockTools(Assistant, {
    lookupWeather: () => new Error('Weather service is unavailable'),
  });

  const result = await session.run({ userInput: "What's the weather in Tokyo?" }).wait();

  await result.expect.nextEvent({ type: 'message' }).judge(llm, {
    intent: 'Should inform the user that an error occurred while looking up the weather.',
  });
}

