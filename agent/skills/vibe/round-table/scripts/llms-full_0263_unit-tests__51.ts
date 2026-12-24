import { type JobContext } from '@livekit/agents';

function resolveDialInfo(ctx: JobContext): DialInfo {
  // In a simulation the scenario supplies the context; in production the job does.
  // Userdata values are typed `unknown`, so `parseDialInfo(value: unknown)` validates.
  const sim = ctx.simulationContext();
  return sim
    ? parseDialInfo(sim.userdata()['dial_info'])
    : parseDialInfo(JSON.parse(ctx.job.metadata || '{}'));
}

