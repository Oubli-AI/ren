class Assistant(Agent):
    async def on_enter(self) -> None:
        handle = self.session.generate_reply(
            instructions=(
                "Greet the caller by picking up where the earlier conversation left off, "
                "and ask how you can help."
            )
        )
        await handle
        if handle.exception() is not None:
            logger.info("the model declined to greet the caller")

