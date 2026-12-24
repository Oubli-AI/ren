function mockWeatherTool(location: string): string {
  if (location === 'Tokyo') {
    return 'sunny with a temperature of 70 degrees.';
  }
  return 'UNSUPPORTED_LOCATION';
}

// Mock a specific tool response
{
  using _mock = voice.testing.withMockTools(Assistant, { lookupWeather: mockWeatherTool });

  let result = await session.run({ userInput: "What's the weather in Tokyo?" }).wait();
  await result.expect.nextEvent({ type: 'message' }).judge(llm, {
    intent: 'Should indicate the weather in Tokyo is sunny with a temperature of 70 degrees.',
  });

  result = await session.run({ userInput: "What's the weather in Paris?" }).wait();
  await result.expect.nextEvent({ type: 'message' }).judge(llm, {
    intent: 'Should indicate that weather lookups in Paris are not supported.',
  });
}

