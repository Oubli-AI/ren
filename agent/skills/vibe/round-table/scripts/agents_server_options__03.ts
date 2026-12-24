const opts = new ServerOptions({
  // path to the agent module, which must export a default Agent object (usually the current file)
  agent: fileURLToPath(import.meta.url),
  // the agent name, used for explicit dispatch
  agentName: 'my-agent',
  // inspect the request and decide if the current agent server should handle it.
  requestFunc,
  // whether the agent can subscribe to tracks, publish data, update metadata, etc.
  permissions,
  // milliseconds to wait for existing jobs to finish when SIGTERM or SIGINT is received
  drainTimeout,
  // the type of agent server to create, either JT_ROOM or JT_PUBLISHER. Defaults to JT_ROOM.
  serverType: JobType.JT_ROOM,
  // a function that reports the current load of the agent server. returns a value between 0-1.
  loadFunc,
  // the maximum value of loadFunc, above which agent server is marked as unavailable.
  loadThreshold,
  // the log level for the agent server and its job processes. defaults to 'info'.
  logLevel: 'info',
})

// start the agent server
cli.runApp(opts);

