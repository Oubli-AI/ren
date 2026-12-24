async def on_enter(self) -> None:
    self.session.generate_reply(instructions="Welcome the user.")  # don't await

