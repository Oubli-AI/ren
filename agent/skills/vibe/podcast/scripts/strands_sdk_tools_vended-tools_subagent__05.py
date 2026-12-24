from strands import Agent
from strands.multiagent.spec import Choice, Option, Preset
from strands.vended_tools.subagent import make_subagent

subagent = make_subagent(
    presets={
        "researcher": Preset(
            instructions="You research topics thoroughly.",
            description="deep research on a topic",
        ),
        "reviewer": Preset(
            instructions="You review code for correctness and style.",
            description="code review",
        ),
    },
    model=Choice([
        Option("fast", "global.anthropic.claude-sonnet-4-6", "quick tasks"),
        Option("deep", "global.anthropic.claude-opus-4-6-v1", "hard problems"),
    ]),
    context=Choice(["none", "all", "no_tools"]),
    tools=Choice(["read", "shell", "write"], multiple=True),
    max_depth=3,
)
agent = Agent(tools=[subagent])
agent("Review the changes in src/main.py for correctness.")
