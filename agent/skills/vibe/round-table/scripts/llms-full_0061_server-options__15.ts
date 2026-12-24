const opts = new ServerOptions({
  agent: fileURLToPath(import.meta.url),
  permissions: {
    canPublish: true,
    canPublishData: true,
    canPublishSources: [],
    canSubscribe: true,
    canUpdateMetadata: true,
    // when set to true, the agent won't be visible to others in the room.
    // when hidden, it will also not be able to publish tracks to the room as it won't be visible
    hidden: false,
  },
});

