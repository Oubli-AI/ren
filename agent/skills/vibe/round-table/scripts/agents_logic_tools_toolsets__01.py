from livekit.agents import Agent, function_tool, RunContext
from livekit.agents.llm import Toolset

@function_tool()
async def lookup_user(context: RunContext, user_id: str) -> dict:
    """Look up a user by ID."""
    return {"name": "Jane Doe", "email": "jane@example.com"}

@function_tool()
async def update_user(context: RunContext, user_id: str, email: str) -> str:
    """Update a user's email address."""
    return f"Updated email for {user_id}."

class MyAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a helpful assistant.",
            tools=[
                Toolset(id="user-management", tools=[lookup_user, update_user])
            ],
        )

