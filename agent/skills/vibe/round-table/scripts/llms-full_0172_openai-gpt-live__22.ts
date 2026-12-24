const logUsage = async () => {
  // gpt-live reports its voice usage about once a minute, and the last of it only on close
  console.log('usage:', session.usage);
};

ctx.addShutdownCallback(logUsage);

