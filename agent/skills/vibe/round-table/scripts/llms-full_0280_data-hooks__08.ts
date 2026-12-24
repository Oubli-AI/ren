const logUsage = async () => {
  for (const usage of session.usage.modelUsage) {
    console.log(`${usage.provider}/${usage.model}:`, usage);
  }
};

ctx.addShutdownCallback(logUsage);

