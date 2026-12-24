# pip install strands-agents
from strands import Agent, AgentSkills

plugin = AgentSkills(skills=["./team-skills", "./project-skills"])
agent = Agent(plugins=[plugin])
