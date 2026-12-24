use strands::CancelOptions;

agent.cancel_handle().cancel(CancelOptions {
    cancel_background_tasks: true,
    ..CancelOptions::default()
});
