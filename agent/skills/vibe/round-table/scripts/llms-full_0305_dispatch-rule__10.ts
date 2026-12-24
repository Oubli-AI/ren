export default {
  async entry(ctx: JobContext) {
    const metadata = JSON.parse(ctx.job.metadata);
    const storeId = metadata.storeId;
    // Route to the correct store based on dispatch metadata
  },
};

