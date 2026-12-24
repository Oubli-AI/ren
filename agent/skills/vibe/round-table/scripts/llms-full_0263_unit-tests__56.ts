import { type JobContext, type SimulationContext, defineAgent } from '@livekit/agents';

// Node.js has no equivalent of Python's `ctx.job_context.primary_session`, so
// keep a handle to the state you want to grade, keyed by the job.
const gradedState = new WeakMap<JobContext, Db>();

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const sim = ctx.simulationContext();
    const db = sim ? seedDb(sim.userdata()) : productionDb();
    if (sim) gradedState.set(ctx, db);
    // Start the session as usual; the agent's tools read and write `db`.
  },
  onSimulationEnd: (ctx: SimulationContext) => {
    const expected = ctx.userdata()['expected_state'];
    if (!expected) return; // grade on the conversation alone

    const db = gradedState.get(ctx.jobContext);
    if (db && !bookingMatches(db, expected)) {
      ctx.fail('final DB state diverged from the expected booking');
    }
  },
});

