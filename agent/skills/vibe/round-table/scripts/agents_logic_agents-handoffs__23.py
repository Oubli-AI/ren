from livekit.agents import Agent

class AccountLookupAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You collect the caller's account number.",
            turn_handling={"endpointing": {"min_delay": 1.2}},
        )

