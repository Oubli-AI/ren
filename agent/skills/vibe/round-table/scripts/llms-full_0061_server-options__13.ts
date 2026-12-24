const opts = new ServerOptions({
  agent: fileURLToPath(import.meta.url),
  host: '0.0.0.0',  // default: all interfaces
  port: 9090,        // default: 8081 in production, random in dev
});

