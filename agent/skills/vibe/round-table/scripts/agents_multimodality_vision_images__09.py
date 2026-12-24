class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice AI assistant.")

    async def on_enter(self):
        room = get_job_context().room

        # Send an image file to the frontend
        await room.local_participant.send_file(
            file_path="path/to/image.png",
            topic="agent-images",
        )

