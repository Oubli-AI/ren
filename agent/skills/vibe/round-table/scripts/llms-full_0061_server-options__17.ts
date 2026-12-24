const opts = new ServerOptions({
  // path to the agent module, which must export a default Agent object
  agent: fileURLToPath(import.meta.url),
  // when omitted, the default is JobType.JT_ROOM
  serverType: JobType.JT_ROOM,
});

