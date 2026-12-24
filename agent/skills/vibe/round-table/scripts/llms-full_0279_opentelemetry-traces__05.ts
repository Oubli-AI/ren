telemetry.setTracerProvider(traceProvider, {
  metadata,
  registerSpanProcessor: (processor) => fanout.add(processor),
  allowPii: false,
});

