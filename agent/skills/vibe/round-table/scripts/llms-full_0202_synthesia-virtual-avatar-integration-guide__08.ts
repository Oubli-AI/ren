try {
  await avatar.start(session, ctx.room);
} catch (e) {
  if (
    e instanceof synthesia.SynthesiaError &&
    (e.type === synthesia.ErrorType.QUOTA_EXCEEDED ||
      e.type === synthesia.ErrorType.FEATURE_NOT_IN_PLAN)
  ) {
    // fall back to an audio-only session
  }
  throw e;
}

