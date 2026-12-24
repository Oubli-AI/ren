const lookupWeather = llm.tool({
  name: 'lookupWeather',
  description: 'Look up weather for a location.',
  parameters: z.object({
    location: z.string(),
  }),
  execute: async ({ location }) => {
    return 'sunny';
  },
});

lookupWeather.id; // "lookupWeather"

