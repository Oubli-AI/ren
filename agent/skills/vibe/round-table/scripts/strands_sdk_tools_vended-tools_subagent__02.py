from strands import Agent
from strands.vended_tools.subagent import subagent

agent = Agent(
    system_prompt="You are a manager.",
    tools=[subagent],
)
agent("Research the latest Python 3.13 features and summarize them.")
