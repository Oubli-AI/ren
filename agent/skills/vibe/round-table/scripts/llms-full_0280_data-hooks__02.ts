import { defineAgent, type JobContext } from '@livekit/agents';
import { writeFile } from 'node:fs/promises';

const onSessionEnd = async (ctx: JobContext) => {
  const report = ctx.makeSessionReport();

  const currentDate = new Date().toISOString().replace(/[:.]/g, '-').slice(0, -5);
  const filename = `/tmp/session_report_${ctx.room.name}_${currentDate}.json`;

  await writeFile(filename, JSON.stringify(report, null, 2));

  console.log(`Session report for ${ctx.room.name} saved to ${filename}`);
};

export default defineAgent({
  entry: async (ctx: JobContext) => {
    await ctx.connect();
    // ...

    ctx.addShutdownCallback(async () => {
      await onSessionEnd(ctx);
    });
  },
});

