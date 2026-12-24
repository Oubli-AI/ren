class MyAgent(Agent):
    async def on_enter(self) -> None:
        print(self.chat_ctx.items)

