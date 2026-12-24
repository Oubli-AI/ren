import sqlite3

from strands import Agent
from strands.multiagent import GraphBuilder, Swarm

builder = GraphBuilder()
builder.add_node(Agent(name="researcher"), "researcher")
builder.add_node(Agent(name="writer"), "writer")
builder.add_edge("researcher", "writer")
graph = builder.build()

swarm = Swarm([Agent(name="analyst"), Agent(name="reporter")])

# The same invocation_state works for both Graph and Swarm
shared_state = {
    "user_id": "user123",
    "session_id": "sess456",
    "debug_mode": True,
    "database_connection": sqlite3.connect(":memory:"),
}

result = graph("Analyze customer data", invocation_state=shared_state)
result = swarm("Analyze customer data", invocation_state=shared_state)
