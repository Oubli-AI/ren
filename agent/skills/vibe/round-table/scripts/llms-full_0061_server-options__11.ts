import { type AgentServer, ServerOptions } from '@livekit/agents';

const computeLoad = (server: AgentServer): Promise<number> => {
  return Math.min(server.activeJobs.length / 10, 1.0);
};

const opts = new ServerOptions({
  agent: fileURLToPath(import.meta.url),
  loadFunc: computeLoad,
  loadThreshold: 0.9,
});

