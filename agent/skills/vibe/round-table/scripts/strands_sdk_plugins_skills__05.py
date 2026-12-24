from strands import Agent, AgentSkills
from strands.vended_tools import file_editor, shell

plugin = AgentSkills(skills="./skills/")

agent = Agent(
    plugins=[plugin],
    tools=[file_editor, shell],
)
