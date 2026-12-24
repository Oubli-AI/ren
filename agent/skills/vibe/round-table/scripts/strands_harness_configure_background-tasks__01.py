from strands_harness import create_harness

agent = create_harness(
    background_tasks={
        "never": ["*"],
        "max_concurrency": 2,
    },
)
